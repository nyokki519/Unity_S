(function () {
  "use strict";
  const core = window.UnityRegistration,
    config = window.UnityRegistrationConfig || {},
    ready = core.readiness(config);
  const $ = (id) => document.getElementById(id),
    form = $("form");
  const panels = ["event-step", "details", "review"];
  let current = "event-step",
    events = core.withSpecialEvents([]),
    selectedId = "",
    activeMonth = "",
    selectedSnapshot = "",
    busy = false,
    firstFeedLoad = true,
    initialDetailsPending = false,
    pageDeparted = false,
    lastFeedAt = 0,
    pendingRefresh = null,
    preparing = false,
    sent = false,
    leftAfterSend = false,
    submittedExperience = null,
    claimInfo = null,
    claimCode = null;
  const originalLineUrl = $("line-link").href;
  const eventActions = form.querySelector(".event-actions");
  const actionsObserver = typeof ResizeObserver === "function" ? new ResizeObserver(updateStickyActions) : null;
  actionsObserver?.observe(eventActions);
  window.addEventListener("resize", updateStickyActions);
  window.visualViewport?.addEventListener("resize", updateStickyActions);
  function updateStickyActions() {
    if (pageDeparted) return;
    const viewportHeight = window.visualViewport?.height || window.innerHeight;
    const fits = actionsObserver && eventActions.getBoundingClientRect().height <= viewportHeight / 2;
    eventActions.style.setProperty("--selection-position", fits ? "sticky" : "static");
  }
  const claimReady = loadClaimConfig();
  async function loadClaimConfig() {
    const helper = window.UnityQrClaim;
    if (!helper || (config.qrInfoUrl && config.qrInfoUrl !== helper.endpoint)) return;
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 4000);
    try {
      const response = await fetch(helper.endpoint, { mode: "cors", credentials: "omit", cache: "no-store", redirect: "error", signal: controller.signal });
      if (response.ok) {
        const info = await response.json();
        if (!leftAfterSend && helper.validate(info, config.entries) && info.entry !== window.UnityGrowthConfig?.formEntry) claimInfo = info;
      }
    } catch {} finally {
      clearTimeout(timer);
      if (!leftAfterSend) {
        updateLineGuide();
        if (current === "review" && !sent) summary($("review-summary"));
      }
    }
  }
  const requestedId = new URL(location.href).searchParams.get("event_id");
  let initialSelection = true;
  const dateFormat = new Intl.DateTimeFormat("ja-JP", {
    timeZone: "Asia/Tokyo",
    month: "long",
    day: "numeric",
    weekday: "short",
  });
  const timeFormat = new Intl.DateTimeFormat("ja-JP", {
    timeZone: "Asia/Tokyo",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
  const eventDateLabel = (e) => dateFormat.format(new Date(e.startsAt)) + " · " + timeFormat.format(new Date(e.startsAt));
  const signature = core.eventSignature;
  const registrationDisplay = event => {
    const info = core.registrationInfo(event);
    if (event?.special) return {area: "別途ご案内", price: "満枠"};
    if (initialDetailsPending && event) return {area: "確認中", price: "確認中"};
    return {area: info.area === "未確定" ? "別途ご案内" : info.area, price: info.price};
  };
  const registrationText = event => {
    const info = registrationDisplay(event);
    return "エリア：" + info.area + " · " + (info.price === "満席" ? info.price : "LINE割：" + info.price);
  };
  function node(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (className) el.className = className;
    return el;
  }
  const venueNotice = "会場の詳細は別途ご案内します";
  function priceCopy(value) {
    const price = node("span", undefined, value === "満席" ? "fee-value fee-unavailable" : "fee-value");
    for (const part of value.split(/(\d[\d,]*円)/g)) {
      if (part) price.append(node(/^\d[\d,]*円$/.test(part) ? "b" : "span", part,
        /^\d[\d,]*円$/.test(part) ? "fee-amount" : "fee-qualifier"));
    }
    return price;
  }
  function registrationCopy(event) {
    const info = registrationDisplay(event);
    const copy = node("small", undefined, "event-location event-registration-info");
    const terms = node("span", undefined, "registration-terms");
    const price = node("span", undefined, "registration-price");
    price.dataset.multiple = String((event?.registrationDetails?.prices?.length || 0) > 1);
    if (info.price !== "満席") price.append(node("span", "LINE割：", "fee-label"));
    price.append(priceCopy(info.price));
    terms.append(node("span", "エリア：" + info.area, "registration-area"), price);
    copy.append(terms, node("span", venueNotice, "venue-note"));
    return copy;
  }
  function selected() {
    return events.find((e) => e.id === selectedId) || null;
  }
  function data() {
    return {
      mode: $("manual-toggle").checked ? "manual" : "published",
      event: selected(),
      eventName: $("eventName").value,
      date: $("date").value,
      name: $("name").value,
      experience:
        form.querySelector('input[name="experience"]:checked')?.value || "",
    };
  }
  function errors(values) {
    for (const key of ["event", "eventName", "date", "name", "experience"]) {
      $("error-" + key).textContent = values[key] || "";
      const input = $(key);
      if (input)
        input.setAttribute("aria-invalid", values[key] ? "true" : "false");
    }
    $("public-events").setAttribute("aria-invalid", values.event ? "true" : "false");
    form.querySelector(".experience-field").setAttribute("aria-invalid", values.experience ? "true" : "false");
    const first = Object.keys(values)[0];
    if (first) {
      const target =
        first === "event"
          ? $("event-list").querySelector("input:not(:disabled)") || $("manual-toggle")
          : first === "experience"
            ? $("experience-first")
            : $(first);
      target?.focus();
    }
    return !first;
  }
  function validate(all) {
    const d = data(),
      values = core.validateRegistration(d);
    if (!all) for (const key of ["name", "experience"]) delete values[key];
    $("date").min = core.japanDate(new Date());
    if (values.event) {
      const expired = d.event && Date.parse(d.event.startsAt) <= Date.now();
      events = events.filter(e => Date.parse(e.startsAt) > Date.now());
      selectedId = "";
      selectedSnapshot = "";
      renderMonthFilters();
      renderEvents();
      if (expired) values.event = "このイベントは開始時刻を過ぎています。別のイベントをお選びください。";
    }
    if (Object.keys(values).length) {
      const panel = values.event || values.eventName || values.date ? "event-step" : "details";
      if (current !== panel) show(panel);
    }
    return errors(values);
  }
  function show(id) {
    current = id;
    for (const panel of panels) $(panel).hidden = panel !== id;
    for (const [index, key] of ["event", "details", "review"].entries()) {
      const step = $("step-" + key);
      step.removeAttribute("aria-current");
      if (panels[index] === id) step.setAttribute("aria-current", "step");
    }
    const heading =
      id === "event-step"
        ? "event-title"
        : id === "details"
          ? "details-title"
          : "review-title";
    $(heading).focus();
  }
  function summary(target, d = data()) {
    const manual = d.mode === "manual";
    const event = d.event;
    const withClaim = target.id === "result-summary" ? Boolean(claimCode) : Boolean(claimInfo);
    const rows = [
      ["イベント", manual ? d.eventName : event?.title],
      [
        "参加日",
        manual
          ? d.date
          : event
            ? eventDateLabel(event)
            : null,
      ],
      ["エリア", core.registrationInfo(manual ? null : event).area === "未確定" ? "別途ご案内" : core.registrationInfo(event).area],
      [core.registrationInfo(manual ? null : event).price === "満席" ? "募集状況" : "LINE割", core.registrationInfo(manual ? null : event).price === "未確定"
        ? "未確定（公式LINEでご確認ください）" : core.registrationInfo(event).price],
      ["お名前", d.name],
      ["参加経験", d.experience === "first" ? "初めて" : "参加したことがある"],
      ["LINEの案内", withClaim ? "完了画面から専用メッセージを送信" : `「${core.lineMessage(d.experience)}」を送信`],
    ];
    target.replaceChildren();
    for (const [title, value] of rows) {
      const row = node("div");
      const description = node("dd", value || "");
      if (title === "LINE割" || title === "募集状況") {
        description.className = "summary-price";
        description.replaceChildren(priceCopy(value || ""));
      }
      if (title === "エリア") description.append(node("small", venueNotice, "venue-note"));
      row.append(node("dt", title), description);
      target.append(row);
    }
  }
  function updateSelection() {
    const choice = selected(), manual = $("manual-toggle").checked;
    $("public-events").setAttribute("aria-required", String(!manual));
    for (const input of $("event-list").querySelectorAll("input")) input.required = !manual;
    $("selected-choice").hidden = !choice || manual;
    $("selection-status").replaceChildren();
    if (choice) {
      const meta = node("span", undefined, "selection-meta");
      const price = node("span", undefined, "selection-price");
      const fee = registrationDisplay(choice).price;
      if (fee !== "満席") price.append("LINE割：");
      price.append(priceCopy(fee));
      meta.append(node("span", eventDateLabel(choice), "selection-date"), price);
      $("selection-status").append(meta, node("strong", choice.title, "selection-name"));
    }
    $("selection-hint").hidden = Boolean(choice) && !manual;
    $("selection-hint").textContent = manual ? "イベント名と参加日を入力して、次へ。" : "イベントを1つ選んで、次へ。";
    $("show-selected-month").hidden = !choice || !activeMonth || choice.special || choice.date.slice(0, 7) === activeMonth;
    updateStickyActions();
  }
  function setMonth(month) {
    activeMonth = month;
    for (const button of $("month-filters").querySelectorAll("button"))
      button.setAttribute("aria-pressed", String(button.dataset.month === activeMonth));
    renderEvents();
  }
  function renderMonthFilters() {
    const months = core.eventMonths(events);
    if (activeMonth && !months.includes(activeMonth)) activeMonth = "";
    const fragment = document.createDocumentFragment();
    for (const month of ["", ...months]) {
      const count = events.filter(e => !e.special && (!month || e.date.startsWith(month))).length;
      const title = month ? Number(month.slice(5)) + "月" : "すべて";
      const button = node("button", undefined, "month-filter");
      button.append(node("span", title), node("span", String(count), "month-count"));
      button.setAttribute("aria-label", title + " " + count + "件");
      button.type = "button";
      button.dataset.month = month;
      button.setAttribute("aria-pressed", String(month === activeMonth));
      if (month) button.setAttribute("aria-label", Number(month.slice(0,4)) + "年" + title + " " + count + "件");
      button.addEventListener("click", () => setMonth(month));
      fragment.append(button);
    }
    $("month-filters").replaceChildren(fragment);
    $("month-filters").hidden = months.length < 2;
  }
  $("show-selected-month").addEventListener("click", () => {
    const choice = selected();
    if (!choice) return;
    setMonth(choice.special ? "" : choice.date.slice(0, 7));
    document.getElementById("event-" + choice.id)?.focus();
  });
  function renderEvents() {
    const visible = core.filterEventsByMonth(events, activeMonth), fragment = document.createDocumentFragment();
    for (const event of visible) {
      const label = node("label", undefined, event.special ? "event-option event-option-special event-option-full" : "event-option");
      const radio = node("input");
      radio.type = "radio";
      radio.name = "event-choice";
      radio.value = event.id;
      radio.id = "event-" + event.id;
      radio.checked = event.id === selectedId;
      radio.disabled = event.special === true;
      if (event.special) radio.setAttribute("aria-label", "クリスマス＆大忘年会は満枠のため選択できません");
      radio.setAttribute("aria-describedby", "error-event");
      const calendar = node("span", undefined, "event-calendar");
      calendar.setAttribute("aria-hidden", "true");
      calendar.append(node("span", Number(event.date.slice(5,7)) + "月"), node("strong", event.date.slice(8)));
      const content = node("span", undefined, "event-content");
      const titleParts = core.eventTitleParts(event.title);
      if (!event.special) radio.setAttribute("aria-label", eventDateLabel(event) + " " + event.title + " " + registrationText(event));
      if (event.special) content.append(node("span", "12/19 Unity SPECIAL EVENT", "special-event-badge"), node("span", "満枠", "special-full-badge"));
      else if (event.category) content.append(node("span", event.category, "event-category"));
      content.append(node("span", eventDateLabel(event), "event-date"), node("strong", event.special ? "クリスマス🤶＆大忘年会" : titleParts.title), registrationCopy(event));
      if (!event.special && titleParts.qualifiers.length) {
        const tags = node("span", undefined, "event-qualifiers");
        for (const qualifier of titleParts.qualifiers) {
          const text = qualifier.replace(/[🌻🌼🔰☕📚🎯🎲\uFE0F]/gu, "").trim() || qualifier;
          if (text) tags.append(node("span", text, "event-tag"));
        }
        if (tags.childNodes.length) content.insertBefore(tags, content.querySelector("small"));
      }
      if (event.special) {
        content.querySelector(".event-date").hidden = true;
        content.insertBefore(node("span", "欲張りparty🎉", "special-event-subtitle"), content.querySelector("small"));
        content.querySelector("small").textContent = "12月19日(土) · 19:30〜";
        content.append(registrationCopy(event));
      }
      if (!event.special) {
        const meta = node("span", undefined, "event-meta");
        const category = content.querySelector(".event-category");
        if (category) meta.append(category);
        meta.append(content.querySelector(".event-date"));
        content.prepend(meta);
      }
      radio.addEventListener("change", () => {
        initialSelection = false;
        selectedId = event.id;
        selectedSnapshot = signature(event);
        $("manual-toggle").checked = false;
        toggleManual();
        errors({});
        updateSelection();
      });
      if (event.special) label.setAttribute("aria-disabled", "true");
      label.append(calendar, content, radio);
      fragment.append(label);
    }
    $("event-list").replaceChildren(fragment);
    const regular = visible.filter(e => !e.special).length;
    $("filter-status").textContent = "通常" + regular + "件" + (visible.some(e => e.special) ? " · 特別枠は全月に表示" : "");
    updateSelection();
  }
  function toggleManual() {
    const manual = $("manual-toggle").checked;
    $("manual-fields").hidden = !manual;
    $("manual-fields").disabled = !manual || !ready;
    $("eventName").required = manual;
    $("date").required = manual;
    if (manual) {
      selectedId = "";
      selectedSnapshot = "";
      for (const input of $("event-list").querySelectorAll("input"))
        input.checked = false;
    }
    updateSelection();
  }
  async function fetchFeed(url, catalog = false) {
    if (
      typeof url !== "string" ||
      !/^https:\/\/unity-analytics\.vercel\.app\/api\/public\/(?:registration-catalog|registration-events|events)$/.test(
        url,
      )
    )
      throw Error("invalid_endpoint");
    const controller = new AbortController(),
      timer = setTimeout(
        () => controller.abort(),
        catalog ? Math.min(25000, Math.max(1000, config.catalogTimeoutMs || 22000)) : Math.min(15000, Math.max(1000, config.timeoutMs || 8000)),
      );
    try {
      const response = await fetch(url, {
        mode: "cors",
        credentials: "omit",
        cache: "no-store",
        redirect: "error",
        signal: controller.signal,
      });
      if (!response.ok) {
        const error = Error("feed_unavailable");
        error.status = response.status;
        throw error;
      }
      const feed = core.normalizeFeed(await response.json());
      feed.receivedAt = Date.now();
      return feed;
    } finally {
      clearTimeout(timer);
    }
  }
  async function loadLegacyFeed() {
    try { return await fetchFeed(config.feedUrl || "https://unity-analytics.vercel.app/api/public/registration-events"); }
    catch (error) {
      if (error.status !== 404) throw error;
      return await fetchFeed(config.monthlyFeedUrl || "https://unity-analytics.vercel.app/api/public/events");
    }
  }
  async function loadFeed() {
    if (config.catalogUrl) {
      try { return await fetchFeed(config.catalogUrl, true); } catch {}
    }
    const legacy = await loadLegacyFeed();
    legacy.detailsUnavailable = Boolean(config.catalogUrl);
    return legacy;
  }
  async function loadInitialFeed() {
    if (!config.catalogUrl) return loadLegacyFeed();
    // Handle both promises immediately; the losing request may fail after return.
    const settle = (promise, kind) => promise.then(feed => ({kind, feed}), error => ({kind, error}));
    const catalog = settle(fetchFeed(config.catalogUrl, true), "catalog");
    const basic = settle(loadLegacyFeed(), "basic");
    const first = await Promise.race([catalog, basic]);
    if (first.kind === "catalog" && first.feed) return first.feed;
    if (first.kind === "basic" && first.feed) applyFeed(first.feed, true);
    const verified = first.kind === "catalog" ? first : await catalog;
    if (verified.feed) return verified.feed;
    const fallback = first.kind === "basic" ? first : await basic;
    if (!fallback.feed) throw fallback.error;
    fallback.feed.detailsUnavailable = true;
    return fallback.feed;
  }
  function canEnrich(previous, next) {
    if (!previous || !next || previous.title !== next.title || previous.startsAt !== next.startsAt) return false;
    if (previous.endsAt && previous.endsAt !== next.endsAt) return false;
    if (previous.location && previous.location !== next.location) return false;
    const before = previous.registrationDetails, after = next.registrationDetails;
    if ((before?.unavailable === true) !== (after?.unavailable === true)) return false;
    if (before?.station && before.station !== after?.station) return false;
    if (before?.prices && JSON.stringify(before.prices) !== JSON.stringify(after?.prices)) return false;
    return true;
  }
  function renderSelectedEvent() {
    const d = data(), eventCard = $("selected-event");
    eventCard.replaceChildren(
      node("span", "選択したイベント", "selection-label"),
      node("strong", d.mode === "manual" ? d.eventName : d.event.title),
      node("span", d.mode === "manual" ? d.date : eventDateLabel(d.event), "selected-date"),
    );
    eventCard.append(registrationCopy(d.mode === "manual" ? null : d.event));
  }
  function applyFeed(feed, provisional = false) {
    if (sent || pageDeparted) return;
    const previous = selected(), wasProvisional = initialDetailsPending, oldPanel = current;
    const focused = document.activeElement;
    const focusMonth = focused?.closest("#month-filters") ? focused.dataset.month : undefined;
    const focusEvent = focused?.name === "event-choice" ? focused.value : null;
    initialDetailsPending = provisional;
    if (!provisional) lastFeedAt = feed.receivedAt;
    events = core.withSpecialEvents(feed.events);
    $("feed-label").textContent = feed.scope === "monthly" ? "今月の公開イベント"
      : feed.months.length === 3 ? "今月・翌月・翌々月の公開イベント" : "今月・翌月の公開イベント";
    let note = "", changed = false;
    if (selectedId) {
      const candidate = selected() || events.find(e => e.aliases.includes(selectedId));
      const enrich = wasProvisional && !provisional && current !== "review" && canEnrich(previous, candidate);
      if (candidate && (signature(candidate) === selectedSnapshot || enrich)) {
        selectedId = candidate.id;
        selectedSnapshot = signature(candidate);
      } else {
        selectedId = ""; selectedSnapshot = ""; changed = true;
        note = "選択したイベントの掲載内容が変更されました。もう一度選んでください。";
        if (current !== "event-step") show("event-step");
      }
    }
    if (initialSelection && requestedId && !$("manual-toggle").checked) {
      const candidate = events.find(e => !e.special && (e.id === requestedId || e.aliases.includes(requestedId)));
      if (candidate) {
        selectedId = candidate.id; selectedSnapshot = signature(candidate); initialSelection = false;
      } else if (!provisional) note = "指定されたイベントは選択できません。一覧から選ぶか自由入力をご利用ください。";
    }
    if (!provisional) initialSelection = false;
    renderMonthFilters(); renderEvents();
    $("event-loading").hidden = true;
    if (current === "details" && !$("manual-toggle").checked && selected()) renderSelectedEvent();
    $("feed-status").dataset.state = provisional ? "preview" : "ready";
    $("feed-status").textContent = note || (provisional ? "イベント一覧を表示しました。エリア・LINE割を確認しています。" : "") ||
      (feed.partial ? "一部のイベント情報を確認できません。未確定の内容は公式LINEでご確認ください。" : "") ||
      (feed.detailsUnavailable ? "エリア・LINE割の金額を確認できませんでした。未確定の内容は公式LINEでご確認ください。" : "") ||
      (events.length ? "" : "現在、選択できる公開イベントはありません。案内を受けたイベントは自由入力できます。");
    if (oldPanel === "event-step" && current === oldPanel && !changed && (focusMonth !== undefined || focusEvent)) {
      const targetEvent = events.find(e => e.id === focusEvent || e.aliases.includes(focusEvent));
      const target = focusMonth !== undefined
        ? [...$("month-filters").querySelectorAll("button")].find(b => b.dataset.month === focusMonth)
        : targetEvent && document.getElementById("event-" + targetEvent.id);
      if (target?.getClientRects().length) target.focus({preventScroll: true});
      else $("event-title").focus({preventScroll: true});
    }
  }
  function refresh() {
    if (busy || sent) return pendingRefresh;
    pendingRefresh = refreshFeed();
    return pendingRefresh;
  }
  async function refreshFeed() {
    if (busy || sent) return;
    busy = true;
    $("refresh-events").disabled = true;
    $("feed-status").textContent = "イベントを読み込んでいます。";
    $("feed-status").dataset.state = "loading";
    $("event-loading").hidden = events.length > 0;
    if (events.length && events.every(e => e.special)) $("filter-status").textContent = "特別枠は選択できます。通常イベントを読み込んでいます。";
    $("public-events").setAttribute("aria-busy", "true");
    try {
      const initial = firstFeedLoad;
      firstFeedLoad = false;
      const feed = await (initial ? loadInitialFeed() : loadFeed());
      applyFeed(feed);
    } catch (error) {
      if (sent || pageDeparted) return;
      initialDetailsPending = false;
      events = core.withSpecialEvents([]);
      if (!events.some(e => e.id === selectedId)) {
        selectedId = "";
        selectedSnapshot = "";
      }
      renderMonthFilters();
      renderEvents();
      $("feed-status").dataset.state = "error";
      $("filter-status").textContent = events.length ? "特別イベントのみ表示しています" : "";
      $("feed-status").textContent =
        (error.name === "AbortError"
          ? "イベントの読み込みがタイムアウトしました。"
          : error.status
            ? "イベント一覧を取得できませんでした。"
            : "イベントの応答を確認できませんでした。") +
        " 案内を受けたイベントは自由入力できます。";
      if (!$("manual-toggle").checked && !selected() && current !== "event-step") show("event-step");
    } finally {
      busy = false;
      $("event-loading").hidden = true;
      $("public-events").setAttribute("aria-busy", "false");
      $("refresh-events").disabled = sent;
    }
  }
  $("manual-toggle").addEventListener("change", () => {
    initialSelection = false;
    toggleManual();
    errors({});
  });
  $("refresh-events").addEventListener("click", refresh);
  $("to-details").addEventListener("click", () => {
    if (!ready || !validate(false)) return;
    renderSelectedEvent();
    show("details");
  });
  $("edit-event").addEventListener("click", () => show("event-step"));
  $("edit-details").addEventListener("click", () => show("details"));
  form.querySelectorAll('input[name="experience"]').forEach((input) =>
    input.addEventListener("change", () => {
      const first = input.value === "first";
      $("first-line-guide").hidden = !first;
      $("error-experience").textContent = "";
      form.querySelector(".experience-field").setAttribute("aria-invalid", "false");
      updateLineGuide();
    }),
  );
  function contactMessage() {
    return claimCode ? window.UnityQrClaim.message(claimCode) : core.lineMessage(contactExperience());
  }
  function contactExperience() {
    return submittedExperience ?? data().experience;
  }
  function updateLineGuide() {
    const first = contactExperience() === "first",
      message = core.lineMessage(contactExperience());
    $("review-line-guide").textContent = first
      ? `申込後は公式LINEを追加し、「${message}」とメッセージをお送りください。`
      : "送信後は従来どおり、公式LINEにて「参加希望」とメッセージをお願いします。";
    if(claimInfo)$("review-line-guide").textContent="送信後、完了画面から公式LINEを開き、入力された専用メッセージをそのまま送信してください。LINEを開くだけでは完了しません。";
    $("result-line-guide").textContent = first
      ? `公式LINEの追加と「${message}」の送信をお願いします。`
      : "公式LINEで「参加希望」とお送りください。";
    $("line-link").textContent = "公式LINEを開く ↗";
    $("copy-line").textContent = `「${message}」をコピー`;
  }
  async function ensureCurrentSelection(panel) {
    const d = data();
    if (d.mode === "manual" || d.event?.special) return true;
    const checkedAt = Date.parse(d.event?.registrationDetails?.checkedAt || "");
    const stale = Date.now() - lastFeedAt >= 300000 || (Number.isFinite(checkedAt) && Date.now() - checkedAt >= 300000);
    if (busy || stale) {
      preparing = true;
      const trigger = $(panel === "details" ? "review-button" : "send-button");
      const label = trigger.textContent, wasDisabled = trigger.disabled;
      trigger.disabled = true;
      trigger.setAttribute("aria-busy", "true");
      trigger.textContent = "最新情報を確認しています…";
      $("sending-status").textContent = "イベントの最新情報を確認しています。";
      try { await refresh(); } finally {
        preparing = false;
        trigger.textContent = label;
        trigger.disabled = sent || wasDisabled;
        trigger.setAttribute("aria-busy", "false");
        $("sending-status").textContent = "";
      }
    }
    return !pageDeparted && !sent && current === panel && validate(true);
  }
  $("review-button").addEventListener("click", async () => {
    if (sent || preparing || !ready || !validate(true)) return;
    if (!await ensureCurrentSelection("details") || current !== "details") return;
    updateLineGuide();
    summary($("review-summary"));
    show("review");
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (sent || preparing || !ready || current !== "review" || !validate(true)) return;
    if (!await ensureCurrentSelection("review") || sent || current !== "review") return;
    let body, submission;
    try {
      submission = data();
      body = core.buildPayload(submission, config);
    } catch {
      $("sending-status").textContent =
        "申込設定を確認できません。公式LINEへお問い合わせください。";
      return;
    }
    const trackingEntry = window.UnityGrowthConfig?.formEntry;
    if (
      typeof trackingEntry === "string" &&
      /^entry\.\d{1,20}$/.test(trackingEntry) &&
      !body.has(trackingEntry)
    ) {
      const tracking = Array.from(
        form.querySelectorAll('input[type="hidden"]'),
      ).find((input) => input.name === trackingEntry);
      if (tracking) body.set(trackingEntry, tracking.value);
    }
    sent = true;
    submittedExperience = submission.experience;
    for (const control of form.querySelectorAll("input, button, select, textarea")) control.disabled = true;
    $("sending-status").textContent = "送信処理中です。画面を閉じずにお待ちください。";
    await claimReady;
    if (leftAfterSend) return;
    const publicEventId = config.entries?.eventId ? body.get(config.entries.eventId) : null;
    if (claimInfo && claimInfo.entry !== window.UnityGrowthConfig?.formEntry && (submission.mode === "manual" || (publicEventId && publicEventId.length <= 128))) {
      try {
        const claim = await window.UnityQrClaim.create(window.crypto);
        if (leftAfterSend) return;
        body.set(claimInfo.entry, claim.hash);
        claimCode = claim.code;
      } catch { claimCode = null; }
    }
    if (leftAfterSend) return;
    form.dispatchEvent(new Event("unity:registration-send"));
    $("send-button").disabled = true;
    $("sending-status").textContent = "送信処理中です。";
    summary($("result-summary"), submission);
    const controller = new AbortController(),
      timer = setTimeout(() => controller.abort(), 15000);
    let transport = false;
    try {
      await fetch(form.action, {
        method: "POST",
        mode: "no-cors",
        credentials: "omit",
        body,
        signal: controller.signal,
      });
      transport = true;
    } catch {
    } finally {
      clearTimeout(timer);
    }
    if (leftAfterSend) return;
    for (const panel of panels) $(panel).hidden = true;
    $("result").hidden = false;
    $("result-title").textContent = transport
      ? "送信処理を行いました"
      : "送信結果を確認できません";
    $("result-message").textContent = transport
      ? contactExperience() === "first"
        ? "公式LINEを追加し、「初参加/参加希望」とメッセージをお送りください。"
        : "次に、公式LINEから「参加希望」のメッセージをお願いします。"
      : "通信が中断されました。すでに届いている可能性もあるため、再送せず公式LINEへお問い合わせください。";
    if (claimCode) {
      $("line-link").href = window.UnityQrClaim.link(claimCode);
      $("line-link").textContent = "LINEで参加QRを受け取る ↗";
      $("result-line-guide").textContent = "LINEを開いて、入力された申込専用メッセージを送信してください。";
      $("copy-line").textContent = "申込専用メッセージをコピー";
      $("result-message").textContent = "送信結果はこの画面では確認できません。LINEで申込確認と参加QRの受け取りへ進んでください。";
    }
    $("result-title").focus();
    const prompt=$("line-send-dialog");
    $("dialog-line-link").href=$("line-link").href;
    $("line-send-description").textContent=claimCode ? "LINEで申込確認と参加QRの受け取りへ進みます。" : "公式LINEで参加希望メッセージを送信してください。";
    $("line-send-step").textContent=claimCode ? "入力済みのメッセージを、そのまま送信する" : `「${contactMessage()}」と入力して送信する`;
    prompt.hidden=false;
    if(typeof prompt.showModal==='function')prompt.showModal();else prompt.setAttribute('open','');
    prompt.scrollTop = 0;
    $("line-send-title").focus({preventScroll: true});
  });
  $("line-send-dialog").addEventListener("keydown", (event) => {
    if (event.key !== "Tab") return;
    const first = $("dialog-line-link"), last = $("close-line-send"), active = document.activeElement;
    if (event.shiftKey && (active === first || active === $("line-send-title"))) {
      event.preventDefault(); last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault(); first.focus();
    }
  });
  $("line-send-dialog").addEventListener("close", () => {
    $("line-send-dialog").hidden = true;
    if (!$("result").hidden) $("line-link").focus();
  });
  $("close-line-send").addEventListener("click",()=>{ const prompt=$("line-send-dialog"); if(typeof prompt.close==='function')prompt.close();else prompt.removeAttribute('open'); prompt.hidden=true; $("line-link").focus(); });
  $("copy-line").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(
        contactMessage(),
      );
      $("copy-status").textContent =
        "コピーしました。LINEに貼り付けてお送りください。";
    } catch {
      $("copy-status").textContent =
        claimCode ? "コピーできませんでした。上のLINEボタンから送信してください。" : `コピーできませんでした。「${contactMessage()}」と入力してお送りください。`;
    }
  });
  $("date").min = core.japanDate(new Date());
  toggleManual();
  if (!ready) {
    $("setup-notice").hidden = false;
    $("contact-fields").disabled = true;
    $("to-details").disabled = true;
    $("review-button").disabled = true;
    $("send-button").disabled = true;
  }
  const localRequested = events.find(e => !e.special && (e.id === requestedId || e.aliases.includes(requestedId)));
  if (localRequested) {
    selectedId = localRequested.id;
    selectedSnapshot = signature(localRequested);
    initialSelection = false;
  }
  renderMonthFilters();
  renderEvents();
  refresh();
  setInterval(() => {
    const focused = document.activeElement;
    const interacting = focused && $("event-step").contains(focused) &&
      focused.matches("input,button,select,textarea,a");
    if (!document.hidden && current === "event-step" && !interacting) refresh();
  }, 300000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && current === "event-step") refresh();
  });
  // Form values remain memory-only and are removed from the back/forward cache.
  window.addEventListener("pagehide", () => {
    pageDeparted = true;
    actionsObserver?.disconnect();
    window.removeEventListener("resize", updateStickyActions);
    window.visualViewport?.removeEventListener("resize", updateStickyActions);
    if (sent) leftAfterSend = true;
    $("dialog-line-link").href=originalLineUrl;
    if($("line-send-dialog").open && typeof $("line-send-dialog").close==='function')$("line-send-dialog").close();
    $("line-send-dialog").removeAttribute('open');$("line-send-dialog").hidden=true;
    if (claimCode) {
      claimCode = null;
      $("line-link").href = originalLineUrl;
      $("line-link").textContent = "公式LINEを開く ↗";
      $("copy-line").textContent = "参加希望をコピー";
      $("copy-status").textContent = "";
    }
    form.reset();
    $("selected-event").replaceChildren();
    $("review-summary").replaceChildren();
    $("result-summary").replaceChildren();
    if (sent) {
      $("line-link").href = originalLineUrl;
      $("line-link").textContent = "公式LINEへ問い合わせる ↗";
      $("result-line-guide").textContent = "再申込せず、公式LINEへお問い合わせください。";
      $("copy-line").hidden = true;
      for (const panel of panels) $(panel).hidden = true;
      $("result").hidden = false;
      $("result-title").textContent = "送信結果を確認できません";
      $("result-message").textContent =
        "送信操作済みです。再送せず公式LINEへお問い合わせください。";
    }
  });
  window.addEventListener("pageshow", (event) => {
    if (event.persisted && !sent) location.reload();
  });
})();
