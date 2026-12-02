# Registration design refresh verification

Prompt/spec: ../specs/2026-12-02-registration-design-refresh.md
Implementation plan: ../plans/2026-12-02-registration-design-refresh.md

Started 2026-12-02 09:18:38 UTC. Earliest completion allowed 11:18:38 UTC; release work started after that time.

## Changes
- Retained the official coffee logo, café photography and one-line heading at normal text sizes.
- Added month filters, date tiles, full event names and a selected-event summary. Special12/19 19:30 event stays pinned. Only display hierarchy changes; submitted names remain exact.
- Unified participant, review, result and LINE layouts, with visible keyboard focus, enlarged-text support and improved measured contrast.
- Kept contact values memory-only, locked the accepted submission snapshot, and prevented late callbacks from restoring data after page departure.
- Showed locally known special events while the public feed loads; preserved manual/special progress on unrelated feed failures.
- Waited for active public-feed refreshes before submitting ordinary events, rejecting removed/changed/unavailable selections.

## Verification
Node core tests:25. Synthetic browser suites cover original registration contracts, seven viewport widths, month selection, contact/QR, expiry, enlarged text, dialogs, contrast over the actual café image, reduced motion/forced colors, long metadata and nine lifecycle scenarios. CI runs Chromium and WebKit on Ubuntu24.04. Browser requests are intercepted; no real answers or LINE messages are sent.

A fresh whole-branch reviewer found one Important pending-refresh/send race. Reproduced failure, fixed with await/revalidation, and covered removal, failure and unchanged responses.

## Decisions
- Used the existing isolated Cloud checkout and feature branch; no additional worktree/dependencies.
- Sticky event actions appear only after a selection. Cost: first next-action is below the list until selection.
- Very long selected-summary names may be visually clamped to two lines. Full names remain in cards, accessible text, review and submission; dates are not clamped.

## Deferred minor findings
- If QR creation fails after configuration succeeds, one result-summary row can mention a dedicated message; the dialog and copy control correctly use the ordinary fallback.
- Times are formatted in Asia/Tokyo, but the redesigned event list lacks an explicit Japan-time label for overseas viewers.

## Limits
Headless WebKit is not a real iPhone test. Google no-cors transport cannot prove an answer was saved; production acceptance was not tested with a real answer. Public event source data is controlled by the existing service. No source reconnection, schema changes, storage or automatic retry was introduced.
