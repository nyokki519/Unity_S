const { test } = require("node:test");
const assert = require("node:assert/strict");
const core = require("../registration-core.js");
const now = new Date("2026-10-31T12:00:00Z");
const event = {
  id: "one",
  title: "交流会",
  startsAt: "2026-11-01T00:30:00+09:00",
  endsAt: null,
  location: "品川",
  category: "交流会",
  url: null,
};
const feed = {
  version: 1,
  timeZone: "Asia/Tokyo",
  months: ["2026-10", "2026-11"],
  events: [event],
};
const config = {
  enabled: true,
  entries: {
    eventName: "entry.1",
    date: "entry.2",
    name: "entry.3",
    experience: "entry.5",
    eventId: "entry.6",
    mode: "entry.7",
  },
};
const input = {
  mode: "published",
  event,
  name: "テスト",
  experience: "first",
};
test("JST date and next-month boundaries are independent of host timezone", () => {
  assert.equal(core.japanDate("2026-10-31T15:30:00Z"), "2026-11-01");
  assert.deepEqual(core.japanMonths(new Date("2026-12-31T15:00:00Z")), [
    "2027-01",
    "2027-02",
    "2027-03",
  ]);
  assert.equal(core.normalizeFeed(feed, now).events[0].date, "2026-11-01");
});
test("published event feed closes exactly two hours before the start", () => {
  const cutoff = now.getTime() + 2 * 60 * 60 * 1000;
  const justBefore = {...event,id:"just-before-cutoff",startsAt:new Date(cutoff + 1).toISOString()};
  const atCutoff = {...event,id:"at-cutoff",startsAt:new Date(cutoff).toISOString()};
  const afterCutoff = {...event,id:"after-cutoff",startsAt:new Date(cutoff - 1).toISOString()};
  const result = core.normalizeFeed({...feed,events:[justBefore,atCutoff,afterCutoff]},now);
  assert.deepEqual(result.events.map(e=>e.id),["just-before-cutoff"]);
  assert.deepEqual(core.validateRegistration({...input,event:justBefore},now),{});
  assert.match(core.validateRegistration({...input,event:atCutoff},now).event,/2時間前/);
  assert.match(core.validateRegistration({...input,event:afterCutoff},now).event,/2時間前/);
});
test("feed excludes started and malformed schedules and projects only public fields", () => {
  const r = core.normalizeFeed(
    {
      ...feed,
      events: [
        event,
        { ...event, id: "old", startsAt: "2026-10-30T12:00:00+09:00" },
        { ...event, id: "bad", startsAt: "2026-11-01 00:30" },
        { ...event, id: "third", startsAt: "2026-12-01T00:30:00+09:00" },
        { ...event, id: "private", is_private: true },
      ],
    },
    now,
  );
  assert.equal(r.events.length, 1);
  assert.equal(r.events[0].id, "one");
  assert.equal(r.events[0].email, undefined);
  assert.equal(
    core.normalizeFeed(
      {
        ...feed,
        events: [
          {
            ...event,
            participant: "private",
            email: "private@example.org",
            url: "javascript:alert(1)",
          },
        ],
      },
      now,
    ).events[0].url,
    null,
  );
});
test("duplicate schedules collapse while their IDs remain selectable", () => {
  const result = core.normalizeFeed({ ...feed, events: [
    event,
    { ...event, id: "duplicate", startsAt: "2026-10-31T15:30:00Z" },
    { ...event, id: "other-place", location: "渋谷" },
    { ...event, id: "later", startsAt: "2026-11-01T02:00:00+09:00" },
  ] }, now);
  assert.equal(result.events.length, 3);
  assert.deepEqual(result.events.find(e => e.id === "one").aliases, ["duplicate"]);
});
test("same-name different schedules are retained and incompatible feed fails", () => {
  assert.equal(
    core.normalizeFeed(
      {
        ...feed,
        events: [
          event,
          { ...event, id: "two", startsAt: "2026-11-01T02:00:00+09:00" },
        ],
      },
      now,
    ).events.length,
    2,
  );
  for (const value of [
    { ...feed, version: 2 },
    { ...feed, timeZone: "UTC" },
    { ...feed, months: ["2026-09", "2026-10"] },
    { ...feed, events: null },
  ])
    assert.throws(() => core.normalizeFeed(value, now));
  const monthly = core.normalizeFeed(
    { version: 1, timeZone: "Asia/Tokyo", month: "2026-10", events: [] },
    now,
  );
  assert.equal(monthly.scope, "monthly");
});
test("experience is required; LINE message differs and no email is required", () => {
  assert.deepEqual(core.validateRegistration(input, now), {});
  assert.ok(
    core.validateRegistration({ ...input, experience: "" }, now).experience,
  );
  assert.deepEqual(
    core.validateRegistration({ ...input, experience: "returning" }, now),
    {},
  );
  assert.equal(core.lineMessage("first"), "初参加/参加希望");
  assert.equal(core.lineMessage("returning"), "参加希望");
});
test("manual dates must be real and not past; published selection is mandatory", () => {
  const manual = {
    ...input,
    mode: "manual",
    eventName: "未掲載の会",
    date: "2026-11-02",
  };
  assert.deepEqual(core.validateRegistration(manual, now), {});
  for (const date of ["2026-02-30", "2026-10-30", ""])
    assert.ok(core.validateRegistration({ ...manual, date }, now).date);
  assert.ok(core.validateRegistration({ ...input, event: null }, now).event);
  assert.ok(core.validateRegistration({ ...input, name: " " }, now).name);
});
test("legacy three entries work; metadata is optional and duplicates are rejected", () => {
  const legacy = {
    enabled: true,
    entries: { eventName: "entry.1", date: "entry.2", name: "entry.3" },
  };
  assert.equal(core.readiness(legacy), true);
  assert.deepEqual(
    [...core.buildPayload(input, legacy, now).keys()],
    ["entry.1", "entry.2", "entry.3"],
  );
  for (const c of [
    { ...legacy, enabled: false },
    { ...legacy, entries: { ...legacy.entries, name: null } },
    { ...legacy, entries: { ...legacy.entries, experience: "entry.3" } },
    { ...legacy, entries: { ...legacy.entries, eventId: "bad" } },
  ]) {
    assert.equal(core.readiness(c), false);
    assert.throws(() => core.buildPayload(input, c, now));
  }
});
test("payload never submits email; verified metadata and manual identity are preserved", () => {
  const body = core.buildPayload(
    { ...input, email: "must-not-submit@example.org" },
    { ...config, entries: { ...config.entries, email: "entry.4" } },
    now,
  );
  assert.equal(body.get("entry.1"), "交流会");
  assert.equal(body.get("entry.2"), "2026-11-01");
  assert.equal(body.get("entry.5"), "初めて");
  assert.equal(body.get("entry.6"), "one");
  assert.equal(body.has("entry.4"), false);
  const manual = core.buildPayload(
    {
      ...input,
      mode: "manual",
      eventName: "未掲載",
      date: "2026-11-02",
      experience: "returning",
    },
    config,
    now,
  );
  assert.equal(manual.get("entry.6"), "");
  assert.equal(manual.get("entry.5"), "参加したことがある");
  assert.equal(manual.get("entry.7"), "自由入力");
});

test('January New Year party is selectable, priced, and expires after its start time', () => {
  const before = new Date('2026-12-19T15:00:00Z');
  const party = core.withSpecialEvents([event], before).find(e => e.id === 'unity-new-year-2027-01-24');
  assert.ok(party);
  assert.equal(party.title, '新年会🎍');
  assert.equal(party.date, '2027-01-24');
  assert.equal(party.startsAt, '2027-01-24T19:30:00+09:00');
  assert.equal(party.special, false);
  assert.equal(party.pinned, true);
  assert.equal(party.local, true);
  assert.equal(core.registrationInfo(party).price, '別途ご案内');
  assert.equal(party.pricePending, true);
  assert.equal(party.registrationDetails.checkedAt, undefined, 'static price must not inherit a stale catalog timestamp');
  assert.deepEqual(core.validateRegistration({...input,event:party}, before), {});
  assert.equal(core.buildPayload({...input,event:party}, config, before).get('entry.1'), '新年会🎍');
  assert.equal(core.buildPayload({...input,event:party}, config, before).get('entry.2'), '2027-01-24');
  assert.equal(core.withSpecialEvents([event, party], before).filter(e => e.id === party.id).length, 1);
  const nextMorning = {...event,id:'jan25-early',date:'2027-01-25',startsAt:'2027-01-24T15:00:00Z'};
  assert.deepEqual(core.withSpecialEvents([nextMorning], before).map(e => e.id), [party.id,'jan25-early']);
  assert.equal(core.withSpecialEvents([], new Date('2027-01-24T17:29:59.999+09:00')).length, 1);
  assert.equal(core.withSpecialEvents([], new Date('2027-01-24T17:30:00+09:00')).length, 0);
  assert.equal(core.withSpecialEvents([], new Date('2027-01-24T19:31:00+09:00')).length, 0);
});

test('pinned New Year event appears in January month filters without blocking other same-day events', () => {
  const party = core.withSpecialEvents([], new Date('2026-12-20T00:00:00+09:00'))[0];
  const sameDay = {...event,id:'jan24-darts',title:'ダーツ交流会',date:'2027-01-24',startsAt:'2027-01-24T13:00:00+09:00'};
  const choices = [sameDay, party];
  assert.deepEqual(core.eventMonths(choices), ['2027-01']);
  assert.deepEqual(core.filterEventsByMonth(choices,'2027-01').map(e=>e.id), [party.id,'jan24-darts']);
  assert.deepEqual(core.filterEventsByMonth(choices,'2027-02').map(e=>e.id), [party.id]);
});

test('January choices are accepted in a three-month feed with legacy two-month compatibility', () => {
 const date=new Date('2026-11-29T00:00:00Z');
 const jan={...event,id:'january',startsAt:'2027-01-15T19:00:00+09:00'};
 const feb={...event,id:'february',startsAt:'2027-02-01T19:00:00+09:00'};
 const result=core.normalizeFeed({...feed,months:['2026-11','2026-12','2027-01'],events:[jan,feb]},date);
 assert.deepEqual(result.events.map(e=>e.id),['january']);
 assert.deepEqual(core.normalizeFeed({...feed,months:['2026-11','2026-12'],events:[jan]},date).events,[]);
});

test('event month choices include the New Year party and remain ordered and unique', () => {
  const party=core.withSpecialEvents([],new Date('2026-12-02T00:00:00Z'))[0];
  const december={...event,id:'dec',date:'2026-12-06',startsAt:'2026-12-06T13:00:00+09:00'};
  const january={...event,id:'jan',date:'2027-01-03',startsAt:'2027-01-03T13:00:00+09:00'};
  assert.deepEqual(core.eventMonths([party,january,december,{...december,id:'dec-two'}]),['2026-12','2027-01']);
  assert.deepEqual(core.eventMonths([party]),['2027-01']);
  assert.deepEqual(core.eventMonths([]),[]);
});
test('event filter counts always match the number of rendered events, including pinned events', () => {
  const party = core.withSpecialEvents([], new Date('2026-12-20T00:00:00+09:00'))[0];
  const december = {...event,id:'dec',date:'2026-12-06',startsAt:'2026-12-06T13:00:00+09:00'};
  const january = {...event,id:'jan',date:'2027-01-03',startsAt:'2027-01-03T13:00:00+09:00'};
  const events = [december, january, party];

  for (const month of ['', '2026-12', '2027-01', '2027-02']) {
    assert.equal(
      core.countEventsByMonth(events, month),
      core.filterEventsByMonth(events, month).length,
      `count for ${month || 'all events'} must match the rendered list`,
    );
  }
  assert.equal(core.countEventsByMonth(events, ''), 3);
  assert.equal(core.countEventsByMonth(events, '2026-12'), 2);
  assert.equal(core.countEventsByMonth(events, '2027-01'), 2);
  assert.equal(core.countEventsByMonth(events, '2027-02'), 1);
});

test('New Year party stays pinned first in every month filter without mutating selection data', () => {
  const party=core.withSpecialEvents([],new Date('2026-12-02T00:00:00Z'))[0];
  const december={...event,id:'dec',date:'2026-12-06',startsAt:'2026-12-06T13:00:00+09:00'};
  const january={...event,id:'jan',date:'2027-01-03',startsAt:'2027-01-03T13:00:00+09:00'};
  const events=[december,january,party];
  assert.deepEqual(core.filterEventsByMonth(events,'2027-01').map(e=>e.id),[party.id,'jan']);
  assert.deepEqual(core.filterEventsByMonth(events,'2027-02').map(e=>e.id),[party.id]);
  assert.deepEqual(core.filterEventsByMonth(events,'').map(e=>e.id),[party.id,'dec','jan']);
  assert.equal(core.filterEventsByMonth(events,'2027-01')[0],party);
  assert.equal(events.length,3);
});

test('title qualifiers remain visible data while the event identity stays unchanged', () => {
 const source='【20代限定】【初参加・初心者🔰歓迎】 ボードゲームカフェ会';
 assert.deepEqual(core.eventTitleParts(source),{title:'ボードゲームカフェ会',qualifiers:['20代限定','初参加・初心者🔰歓迎']});
 assert.deepEqual(core.eventTitleParts('普通の交流会'),{title:'普通の交流会',qualifiers:[]});
 assert.deepEqual(core.eventTitleParts('カフェ【読書会】'),{title:'カフェ【読書会】',qualifiers:[]});
 assert.deepEqual(core.eventTitleParts('【イベント名のみ】'),{title:'【イベント名のみ】',qualifiers:[]});
 assert.deepEqual(core.eventTitleParts(null),{title:'',qualifiers:[]});
 const original={...event,title:source};
 assert.equal(core.buildPayload({...input,event:original},config,now).get('entry.1'),source);
 assert.equal(original.title,source);
});

test('catalog details preserve verified base fees, aliases and identity rather than merging external events',()=>{
 const details={station:'品川',prices:[{label:'早割1',amount:1300}],currency:'JPY',basis:'early_bird_base_fee',checkedAt:now.toISOString()};
 const r=core.normalizeFeed({...feed,events:[{...event,aliases:['tunagate-93279-101'],registrationDetails:details},{...event,id:'other',aliases:['tunagate-93279-102'],registrationDetails:details}]},now);
 assert.equal(r.events.length,2);assert.equal(r.events[0].registrationDetails.prices[0].amount,1300);assert.ok(r.events[0].aliases.includes('tunagate-93279-101'));
 assert.deepEqual(core.registrationInfo(r.events[0]),{area:'品川',price:'1,300円'});
 assert.equal(core.eventSignature(r.events[0]),core.eventSignature({...r.events[0],registrationDetails:{...details,checkedAt:new Date(now.getTime()+1000).toISOString()}}));
 assert.notEqual(core.eventSignature(r.events[0]),core.eventSignature({...r.events[0],registrationDetails:{...details,prices:[{label:'早割1',amount:1500}]}}));
});
test('missing, invalid, stale and total-based fees become unknown without hiding the event',()=>{
 const good={station:'品川',prices:[{label:'早割1',amount:1300}],currency:'JPY',basis:'early_bird_base_fee',checkedAt:now.toISOString()};
 for(const registrationDetails of [null,{...good,basis:'total'},{...good,prices:[{label:'早割1',amount:-1}]},{...good,prices:[]},{...good,checkedAt:'2020-01-01T00:00:00Z'},{...good,prices:[{label:'a',amount:100},{label:'b',amount:'500'}]}]){
  const e=core.normalizeFeed({...feed,events:[{...event,registrationDetails}]},now).events[0];assert.ok(e);assert.equal(core.registrationInfo(e).price,'未確定');
 }
 assert.deepEqual(core.registrationInfo(null),{area:'未確定',price:'未確定'});
});

test('a single age-specific early price keeps its eligibility visible',()=>{
 assert.equal(core.registrationInfo({registrationDetails:{station:'品川',prices:[{label:'30代 早割チケット',amount:4200}]}}).price,'30代 4,200円');
});

test('events marked unavailable cannot be selected or submitted', () => {
 const full={...event,registrationDetails:{unavailable:true}};
 assert.ok(core.validateRegistration({...input,event:full},now).event);
 assert.throws(()=>core.buildPayload({...input,event:full},config,now));
 assert.equal(core.registrationInfo(full).price,'満席');
});
test('unavailable metadata hides even valid amounts and changes the selection signature',()=>{
 const now=new Date('2026-12-02T09:00:00Z');
 const details={station:'品川',currency:'JPY',basis:'early_bird_base_fee',checkedAt:now.toISOString(),prices:[{label:'早割',amount:1800}]};
 const payload={version:1,timeZone:'Asia/Tokyo',months:core.japanMonths(now),events:[{id:'full-test',title:'ダーツ会',startsAt:'2026-12-06T05:00:00Z',registrationDetails:details}]};
 const open=core.normalizeFeed(payload,now).events[0];
 payload.events[0].registrationDetails={...details,unavailable:true};
 const full=core.normalizeFeed(payload,now).events[0];
 assert.equal(full.registrationDetails.prices,null);
 assert.equal(core.registrationInfo(full).price,'満席');
 assert.notEqual(core.eventSignature(open),core.eventSignature(full));
 payload.events[0].registrationDetails={...details,unavailable:'true'};
 assert.equal(core.registrationInfo(core.normalizeFeed(payload,now).events[0]).price,'1,800円');
});
