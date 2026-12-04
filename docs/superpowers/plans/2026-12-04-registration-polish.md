# Registration UI Polish Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline; fresh final review before merge.

**Goal:** Apply all7 agreed UI improvements to the existing production registration flow.
**Architecture:** Minimal DOM presentation helpers plus consolidated CSS tokens. Native controls, source data and submission state machine remain authoritative.
**Tech Stack:** Existing vanilla HTML/CSS/JS, node:test, Playwright Chromium/WebKit CI.
**Spec:** docs/superpowers/specs/2026-12-04-registration-polish-design.md

## Global Constraints

Official logo/café assets; no deps/fonts/real submissions. Preserve full source identity/payloads and all early price categories, first/returning LINE messages, QR lifecycle, date fit, headline1line, special event exact naming/pinning, venue note below area. Touch44px/input16px, long text/200%/forced colors/reduced motion supported.

## Review Focus

- Display-only emoji cleanup must not change source identity or posted event names.
- Multiple/zero/unknown/provisional fees must stay complete at every stage.
- Result prioritizes LINE without claiming Google saved or QR issued.
- Sticky selection and long text cannot obscure mobile controls.
- DOM changes cannot resurrect personal data after page departure or change QR message type.

### Task1: Cohesive presentation and LINE next step

Files: registration.js (safe rendering only), registration.css (one coherent token/rule set), index.html (result source order/asset revision), tools/check-registration-polish.py, .github/workflows/tracking-test.yml.

- [x] Capture baseline public data at390/1440; inspect actual images.
- [x] Write new browser checks for source-safe tags, fee hierarchy/all stages, selection price, LINE-before-summary and unchanged transport truth. Run RED.
- [x] Implement structured area/fee output, visible tags and selection price; preserve full strings in aria/payload.
- [x] Consolidate CSS and tune compact cards, photo/surface separation, typography, tokens, special accent, controls, summary/dialog/result.
- [x] Move result LINE guide ahead of summary; shorten the generic LINE button only, preserve dedicated QR flow and uncertainty wording.
- [x] Focused browser/Node tests then existing8 browser suites. Inspect after screenshots, 320–1440px and200% text. Fix evidenced failures.
- [ ] Fresh whole-branch review, commit/PR, Chromium/WebKit CI, merge and actual production GET-only check/screenshots.
