# Unity Registration Design Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Improve the entire existing registration UI while preserving submission and contact contracts, working for at least two hours.
**Architecture:** Retain static HTML/CSS and the existing pure core/controller split. Add pure month-filter helpers to the core, render richer accessible event cards in the controller, and centralize the visual system in the existing stylesheet. Keep the API and all external delivery configurations unchanged.
**Tech Stack:** HTML, CSS, browser JavaScript, Node tests, Python Playwright.
**Spec:** docs/superpowers/specs/2026-12-02-registration-design-refresh.md

## Global Constraints
- Start 2026-12-02 09:18:38 UTC; do not complete before 11:18:38 UTC.
- No actual answers, external messages or new storage of names/claim tokens.
- Keep three-month feed compatibility, Unity-only scope, special event exact copy and 2026-12-19 19:30 JST deadline.
- Preserve one-line heading, actual coffee-cup logo and existing café image.
- No new frontend dependencies or invented event facts.

## Review Focus
- A selected event in another month remains selected and findable; filtering must not silently change a submission.
- Pinned special event does not produce a false empty state when a month has no regular events.
- API refresh or failure must not leave a previously selected vanished event ready to submit.
- Keyboard focus must reach the relevant input on validation, not a hidden panel or unrelated free-entry toggle.
- Opening LINE and returning, QR enabled/disabled and clipboard failure must retain honest completion wording and existing privacy behavior.

---

### Task 1: Baseline evidence and event-discovery behavior
**Files:** Modify registration-core.js, tests/registration-core.test.cjs; create report artifacts under /workspace/reports/registration-design-refresh-2026-12-02.
**Interfaces:** `eventMonths(events)` returns unique ordered YYYY-MM values for regular events; `filterEventsByMonth(events, month)` keeps special cards at top and regular events in the requested month; empty/all month returns every event. Existing event shape remains unchanged.
- [x] Capture current mobile/desktop and every primary form step with synthetic offline data; inspect saved images.
- [x] Write failing core tests for distinct ordered months, special-only lists, empty lists, month filtering without mutation, year rollover and selection-independent filtering.
- [x] Implement helpers, run focused tests then node --test tests/*.test.cjs. Expected all pass.
- [x] Commit feature behavior and ledger evidence.

### Task 2: Event picker, compact brand and visual system
**Files:** Modify index.html, registration.css, registration.js; add tools/check-registration-design.py.
**Interfaces:** HTML adds #month-filters, #filter-status, #selected-choice and #selection-status. Existing DOM IDs remain compatible. Controller uses core helpers, keeps selectedId as independent state, updates selected-choice text and filter controls. Buttons have aria-pressed and native keyboard behavior.
- [x] Add browser tests that fail before filters exist: choose January, switch month, preserve choice, return to chosen event; special remains pinned; empty month text is accurate.
- [x] Implement compact responsive hero, date tiles, category badges, month buttons, selected-choice and form actions; do not alter submission payloads.
- [x] Verify normal list, long names, no venue, API failure, deep links, no-JS; 320/360/390/430/768/1024/1440px and short screens.
- [x] Run full browser regression and core suite; inspect accepted screenshots; commit.

### Task 3: Participant, review, results and accessibility
**Files:** Modify index.html, registration.js, registration.css and browser checks.
**Interfaces:** Existing show/errors/updateLineGuide/contactMessage functions remain controller entry points; existing Form and LINE IDs preserve compatibility.
- [x] Add failing tests for event-error focus on available event radio, experience-error semantics, QR-aware summary copy, actual selected datetime and unknown transport state.
- [x] Implement consistent input cards, concise purpose/first-time guidance, readable review and result layouts, unified LINE instructions and mobile-safe dialog.
- [x] Verify no unintended submit with Enter, one POST, first/returning, QR config fail closed, manual identity, no PII growth, unknown outcome and BFCache.
- [x] Inspect focused/checked/error/disabled states, contrast and reduced motion; commit.

### Task 4: Quality loops and release
**Files:** Test utilities as needed, docs evidence and release revision tokens.
- [x] Review all screenshots at target widths, 200% text/zoom equivalent, horizontal overflow and content clipping; fix demonstrated issues with regression coverage.
- [x] Inspect network payloads in mocks, external link safety, semantic landmarks, focus order, touch targets, performance and loading/empty/error states.
- [x] Reassess unfinished design issues if the two-hour condition has not been met. Record meaningful findings, changes and verified evidence, not idle time.
- [x] Obtain a fresh whole-branch review; fix important findings, record minor decisions.
- [x] Run full appropriate checks and verify stylesheet/script release tokens are consistent.
- [ ] At or after the required time, publish through the authorized GitHub workflow, verify production artifacts and public event data, and report elapsed time plus limitations.
