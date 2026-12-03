# Initial event speed implementation plan
Spec: ../specs/2026-12-03-initial-event-speed.md
Use native implementation with one fresh final reviewer under requesting-code-review.

1. Record actual basic/catalog endpoint timing and a controlled4second catalog-delay baseline using public data replay. No real writes.
2. Extend synthetic harness with independently pending basic/catalog responses, metadata-specific events/failures. Write check-registration-speed.py RED cases for parallel preview, safe enrichment, changed/removed selection, confirmation gating, winner precedence, failure, future deep links, focus preservation and post-send/departure guards.
3. In registration.js add initial-only parallel load, shared feed application and safe unknown→known enrichment; keep the existing pending-refresh promise until final resolution. Render selected details without resetting participant input. Add bounded focus restoration and a page-departure guard. No backend changes.
4. Run speed suite GREEN, Node and all existing browser suites; update cache revisions/CI. Inspect mobile/desktop captures, compare before/after replay times without conflating provisional display with verified fees.
5. Fresh read-only review, fix concrete findings with regression tests. Publish through reviewed PR/green Chromium+WebKit CI. Verify production assets, read-only live list/metadata and document limits.

Review focus: partial metadata cannot pass confirmation early; explicit user choice beats late deep link; a changed/removed event cannot be enriched into a previous selection; secondary response cannot overwrite winning verified data; input/focus and privacy survive asynchronous updates.
