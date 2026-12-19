/* Pure registration rules. No storage, network, logging or analytics. */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.UnityRegistration = api;
})(typeof window === "object" ? window : globalThis, function () {
  "use strict";
  const entryKeys = [
    "eventName",
    "date",
    "name",
    "experience",
    "eventId",
    "mode",
  ];
  const registrationLeadMs = 2 * 60 * 60 * 1000;
  const dateFormatter = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Tokyo",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
  function japanDate(value) {
    const date = new Date(value);
    if (!Number.isFinite(date.getTime())) throw Error("invalid_date");
    return dateFormatter.format(date);
  }
  function japanMonths(now = new Date()) {
    const date = japanDate(now);
    const [year, month] = date.split("-").map(Number);
    return [
      date.slice(0, 7),
      japanDate(new Date(Date.UTC(year, month, 1))).slice(0, 7),
      japanDate(new Date(Date.UTC(year, month + 1, 1))).slice(0, 7),
    ];
  }
  const clean = (value, max) =>
    typeof value === "string" ? value.trim().slice(0, max) : "";
  function eventTitleParts(value) {
    const original = clean(value, 300), qualifiers = [];
    let title = original, match;
    while ((match = title.match(/^【([^【】]+)】\s*/u)) && match[1].trim()) {
      qualifiers.push(match[1]);
      title = title.slice(match[0].length);
    }
    return title.trim() ? {title: title.trim(), qualifiers} : {title: original, qualifiers: []};
  }
  function eventMonths(events) {
    return [...new Set(events.filter(e => !e.special && validDate(e.date))
      .map(e => e.date.slice(0, 7)))].sort();
  }
  function filterEventsByMonth(events, month) {
    return [
      ...events.filter(e => e.pinned === true),
      ...events.filter(e => e.pinned !== true && e.special),
      ...events.filter(e => e.pinned !== true && !e.special && (!month || e.date?.startsWith(month + "-"))),
    ];
  }
  function countEventsByMonth(events, month) {
    return filterEventsByMonth(events, month).length;
  }
  function registrationDetails(value, now) {
    if (!value || value.currency !== "JPY" || value.basis !== "early_bird_base_fee" ||
      typeof value.checkedAt !== "string" || !Number.isFinite(Date.parse(value.checkedAt)) ||
      Date.parse(value.checkedAt) > now.getTime() + 300000 || now.getTime() - Date.parse(value.checkedAt) > 86400000) return null;
    const validText = (v, max) => typeof v === "string" && v.trim().length > 0 && v.length <= max && !/[\x00-\x1f\x7f]/.test(v);
    const station = validText(value.station, 30) ? value.station.trim() : null;
    let prices = null;
    if (Array.isArray(value.prices) && value.prices.length > 0 && value.prices.length <= 6 &&
      value.prices.every(p => p && validText(p.label, 80) && Number.isSafeInteger(p.amount) && p.amount >= 0 && p.amount <= 1000000) &&
      new Set(value.prices.map(p => p.label.trim())).size === value.prices.length)
      prices = value.prices.map(p => ({label: p.label.trim(), amount: p.amount})).sort((a,b) => a.label.localeCompare(b.label) || a.amount-b.amount);
    return {station, prices: value.unavailable === true ? null : prices, checkedAt: value.checkedAt, ...(value.unavailable === true ? {unavailable: true} : {})};
  }
  function registrationInfo(event) {
    const details = event?.registrationDetails;
    const area = details?.station ? details.station.replace(/駅$/, "") : "未確定";
    const yen = value => value.toLocaleString("ja-JP") + "円";
    const label = value => value.replace(/早割(?:チケット|[0-9０-９]+)?/g, "").replace(/[【】🌻🌼]/gu, "").replace(/\s+/g, " ").trim();
    const price = details?.unavailable === true ? "満席" : details?.prices ? details.prices.map(p => {
      const qualifier = label(p.label);
      const shown = details.prices.length > 1 ? qualifier || p.label : qualifier;
      return (shown ? shown + " " : "") + yen(p.amount);
    }).join(" ／ ") : event?.pricePending === true ? "別途ご案内" : "未確定";
    return {area, price};
  }
  function eventSignature(event) {
    return JSON.stringify([event.id,event.title,event.startsAt,event.endsAt,event.location,
      event.registrationDetails?.station || null,event.registrationDetails?.prices || null,event.registrationDetails?.unavailable === true,event.priceLabel || null,event.pricePending === true,event.pinned === true]);
  }
  // One-off event maintained separately from the Tunagate public-event feed.
  // Keep this as a normal selectable event; capacity is not hard-coded in the UI.
  const pinnedEvent = {
    id: "unity-new-year-2027-01-24",
    title: "新年会🎍",
    date: "2027-01-24",
    startsAt: "2027-01-24T19:30:00+09:00",
    endsAt: "2027-01-24T22:30:00+09:00",
    location: null,
    category: "特別イベント",
    url: null,
    special: false,
    pinned: true,
    local: true,
    priceLabel: "参加費",
    pricePending: true,
    aliases: [],
    registrationDetails: {
      station: null,
      prices: null,
    },
  };
  function withSpecialEvents(events, now = new Date()) {
    const rest = events.filter(e => e.id !== pinnedEvent.id);
    if (Date.parse(pinnedEvent.startsAt) - registrationLeadMs <= now.getTime()) return rest;
    return [...rest, { ...pinnedEvent, aliases: [] }].sort(
      (a, b) => Date.parse(a.startsAt) - Date.parse(b.startsAt) || a.id.localeCompare(b.id),
    );
  }
  function normalizeFeed(payload, now = new Date()) {
    const months = japanMonths(now);
    let scope;
    if (
      !payload ||
      payload.version !== 1 ||
      payload.timeZone !== "Asia/Tokyo" ||
      !Array.isArray(payload.events) ||
      payload.events.length > 10000
    )
      throw Error("invalid_feed");
    if (
      Array.isArray(payload.months) &&
      (JSON.stringify(payload.months) === JSON.stringify(months) ||
        JSON.stringify(payload.months) === JSON.stringify(months.slice(0, 2)))
    )
      scope = "upcoming";
    else if (payload.month === months[0]) scope = "monthly";
    else throw Error("invalid_feed_period");
    const seen = new Set();
    const schedules = new Map();
    const events = [];
    for (const row of payload.events) {
      if (
        !row ||
        typeof row.id !== "string" ||
        !row.id ||
        row.id.length > 200 ||
        seen.has(row.id) ||
        !clean(row.title, 300) ||
        typeof row.startsAt !== "string" ||
        !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(
          row.startsAt,
        )
      )
        continue;
      const instant = Date.parse(row.startsAt);
      if (!Number.isFinite(instant) || instant - registrationLeadMs <= now.getTime()) continue;
      const date = japanDate(instant);
      if (
        !(scope === "monthly" ? [months[0]] : payload.months).includes(date.slice(0, 7))
      )
        continue;
      if (
        row.is_private === true ||
        row.is_public === false ||
        [
          "private",
          "draft",
          "cancelled",
          "canceled",
          "deleted",
          "unlisted",
        ].includes(row.status)
      )
        continue;
      let url = null;
      try {
        const link = new URL(row.url);
        if (
          link.protocol === "https:" &&
          ["tunagate.com", "www.tunagate.com"].includes(link.hostname) &&
          !link.username &&
          !link.password &&
          /^(?:\/event\/\d+\/?|\/circle\/93279\/events\/[1-9]\d{0,14})$/.test(link.pathname) &&
          !link.search &&
          !link.hash
        )
          url = link.href;
      } catch {}
      seen.add(row.id);
      const event = {
        id: row.id,
        title: clean(row.title, 300),
        startsAt: new Date(instant).toISOString(),
        date,
        endsAt:
          typeof row.endsAt === "string" &&
          Number.isFinite(Date.parse(row.endsAt)) &&
          Date.parse(row.endsAt) >= instant
            ? row.endsAt
            : null,
        location: clean(row.location, 250) || null,
        category: clean(row.category, 80) || null,
        url,
        aliases: Array.isArray(row.aliases) ? [...new Set(row.aliases.filter(a => typeof a === "string" && /^[A-Za-z0-9][A-Za-z0-9:_.-]{0,199}$/.test(a) && a !== row.id))].slice(0,10) : [],
        registrationDetails: registrationDetails(row.registrationDetails, now),
      };
      const key = JSON.stringify([
        event.title, event.startsAt, event.endsAt && new Date(event.endsAt).toISOString(),
        event.location, event.category, event.url,
        event.aliases.find(a => /^tunagate-93279-[1-9]\d{0,14}$/.test(a)) || (/^tunagate-93279-[1-9]\d{0,14}$/.test(event.id) ? event.id : null),
      ]);
      const existing = schedules.get(key);
      if (existing) existing.aliases.push(event.id, ...event.aliases);
      else {
        schedules.set(key, event);
        events.push(event);
      }
    }
    return {
      scope,
      months: scope === "monthly" ? [months[0]] : payload.months,
      partial: payload.partial === true,
      events: events.sort(
        (a, b) =>
          a.startsAt.localeCompare(b.startsAt) || a.id.localeCompare(b.id),
      ),
    };
  }
  function validDate(value) {
    if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value))
      return false;
    const d = new Date(value + "T00:00:00Z");
    return (
      Number.isFinite(d.getTime()) && d.toISOString().slice(0, 10) === value
    );
  }
  function validateRegistration(data, now = new Date()) {
    const errors = {};
    const eventStart = Date.parse(data.event?.startsAt || "");
    const eventClosed = Number.isFinite(eventStart) && eventStart - registrationLeadMs <= now.getTime();
    if (data.mode === "manual") {
      if (!clean(data.eventName, 300))
        errors.eventName = "イベント名を入力してください。";
      if (!validDate(data.date) || data.date < japanDate(now))
        errors.date = "本日以降の正しい参加日を選んでください。";
    } else if (
      data.mode !== "published" ||
      !data.event ||
      typeof data.event.id !== "string" ||
      !clean(data.event.title, 300) ||
      !Number.isFinite(Date.parse(data.event.startsAt)) ||
      eventClosed ||
      data.event.special === true ||
      data.event.registrationDetails?.unavailable === true
    )
      errors.event = data.event?.registrationDetails?.unavailable === true
        ? "このイベントは満席です。別のイベントを選択してください。"
        : eventClosed
          ? "申込受付は開催2時間前に終了しています。"
          : "参加するイベントを選んでください。";
    if (
      !clean(data.name, 100) ||
      typeof data.name !== "string" ||
      data.name.trim().length > 100 ||
      /[\x00-\x1f\x7f]/.test(data.name)
    )
      errors.name = "お名前を100文字以内で入力してください。";
    if (!["first", "returning"].includes(data.experience))
      errors.experience = "参加経験を選んでください。";
    return errors;
  }
  function readiness(config) {
    if (config?.enabled !== true) return false;
    const required = ["eventName", "date", "name"];
    if (required.some((key) => !config.entries?.[key])) return false;
    const values = entryKeys
      .map((key) => config.entries?.[key])
      .filter((value) => value !== null && value !== undefined);
    return (
      values.every(
        (v) => typeof v === "string" && /^entry\.\d{1,20}$/.test(v),
      ) && new Set(values).size === values.length
    );
  }
  function buildPayload(data, config, now = new Date()) {
    if (!readiness(config)) throw Error("registration_not_configured");
    if (Object.keys(validateRegistration(data, now)).length)
      throw Error("invalid_registration");
    const manual = data.mode === "manual";
    const body = new URLSearchParams();
    const values = {
      eventName: manual ? data.eventName.trim() : data.event.title,
      date: manual ? data.date : japanDate(data.event.startsAt),
      name: data.name.trim(),
      experience: data.experience === "first" ? "初めて" : "参加したことがある",
      eventId: manual ? "" : data.event.id,
      mode: manual ? "自由入力" : "公開イベント",
    };
    for (const key of entryKeys)
      if (config.entries[key]) body.set(config.entries[key], values[key]);
    return body;
  }
  function lineMessage(experience) {
    return experience === "first" ? "初参加/参加希望" : "参加希望";
  }
  return {
    eventTitleParts,
    registrationInfo,
    eventSignature,
    eventMonths,
    filterEventsByMonth,
    countEventsByMonth,
    withSpecialEvents,
    lineMessage,
    japanDate,
    japanMonths,
    normalizeFeed,
    validateRegistration,
    readiness,
    buildPayload,
  };
});
