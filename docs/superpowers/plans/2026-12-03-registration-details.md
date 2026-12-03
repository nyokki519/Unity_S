# Registration live details implementation plan
> Use superpowers:executing-plans for native implementation; one fresh final reviewer.

Goal: Automatically discover future public Unity events and show verified station/early-bird base fees.
Spec: ../specs/2026-12-03-registration-details.md
Architecture: Independent bounded server catalogue; legacy API fallback; optional validated frontend details. No new SQL/dependencies/credentials or actual submissions.

## Review Focus
- Different external IDs with identical titles/dates are not merged; aliases keep existing deep links working.
- Cancellation/private DB rows veto even when their stored dates are outside the public window.
- Fees cannot silently use a ticket total, cheapest organizer ticket or one of several unresolved categories.
- Source structure changes/timeouts do not show stale verified prices or disable the existing form.
- Routine checkedAt changes preserve selection; actual station/price changes require reselection before send.

### Task1: Public-source parsers and bounded catalog loader
Files: Analytics lib/registration-html.ts, lib/registration-catalog.ts, lib/registration-catalog-loader.ts; tests/registration-catalog.test.ts and registration-catalog-loader.test.ts.
Interfaces: parseIndex(html,page): {ids,title,dateHint,pages}; parseEventPage(html,id): {title,startsAt,endsAt,station,tickets}; parseFeePage(html,eventId,planId,ticketName): number|null; createCatalogLoader({fetcher,lookup,clock}) returns async(): Promise<catalog>. Details {station,prices:[{label,amount}]|null,currency:'JPY',basis:'early_bird_base_fee',checkedAt}; aliases:string[].
- [ ] Write/run RED tests for base1300/total1800, multi-category4200, closed/organizer/ambiguous fees, event/plan mismatch, invalid dates, unknown station and unsafe/paginated links.
- [ ] Implement minimal bounded inert HTML parsing and fee association. Run focused tests GREEN.
- [ ] RED loader tests for unknown new event after cache expiry, shared cache, metadata failure, DB veto irrespective of date, monthly rollover, stream/body/redirect/deadline safety and recognized terminal page.
- [ ] Implement loader (5min sanitized cache,20sec total,per-request5sec,6 workers,max10 listing pages/300 listing cards/60 candidates/120 GETs/1MB body). At caps/structural discovery failure return503; per-event failures retain known public DB event with unknown details or mark partial.
- [ ] Full npm test, typecheck/build; commit.

### Task2: Catalog route and client details
Files: Analytics app/api/public/registration-catalog/route.ts; Unity_S registration-core.js, registration.js, registration.css, registration-config.js, tests/registration-core.test.cjs, tools/check-registration-metadata.py, tools/registration_test_support.py, tracking-test workflow.
Interfaces: new route resolves external IDs via DB tunagate_event_id, returns version1/months/timeZone/events+aliases+registrationDetails; preserves legacy route. Client validates optional details with strict yen/category/length/basis/currency/time checks, metadata-free rows remain selectable.
- [ ] Route tests RED for CORS/no-store, no private response fields, DB missing and service503.
- [ ] Implement route and document live update latency (5min at warm instances, on next request).
- [ ] Core RED tests for valid details/aliases, malformed and old details becoming unknown, distinct event identities, stable semantic signature.
- [ ] Implement client normalization, format helper, metadata-aware signature, catalog URL priority with legacy fallback on fetch/validation failure. Increase catalog timeout22sec only; keep legacy8sec.
- [ ] Browser RED: station/price on cards/details/review/result; unknown/manual/special; multi-age wrap; actual price change resets selection, checkedAt-only update preserves it; invalid catalog fallback.
- [ ] Implement compact metadata row. Existing Google payload fields remain unchanged. Run core and all browser regression suites; inspect320/390/1440 screenshots. Commit.

### Task3: Review and staged release
- [ ] One fresh whole-change review, Important/Critical fixes through RED/GREEN and whole suites; record other findings.
- [ ] Push reviewable PRs, verify both repository CI. Publish Analytics first; GET check actual discovery and base fees. Do not expose secrets/HTML/participants.
- [ ] Update asset revisions; publish frontend only after API ready or retain proven fallback. Verify deployed bytes plus GET-only browser screenshots and no extra Google fields.
- [ ] Report actual live results, on-demand5min cache behavior, source dependency and unknown prices; no unverified claims of permanent scraping reliability.
