# Tasks: UI/UX Craft and Console Polish

## Phase 1: Setup
- [x] T001 Branch `006.1-ui-ux-craft`; add `ui` motion keys to config model, `config.yaml`, and config-reference
- [x] T002 [P] `design-system/motion.ts` defaults and reduced-motion helper with unit tests

## Phase 2: Foundational
- [x] T003 Failing tests then `HoldToConfirm`, `OdometerNumber`, fuzzy search, recent ETFs
- [x] T004 Wire ConfirmDialog kill-switch / live / rollback to hold-to-confirm

## Phase 3: US1 Controls (P1)
- [x] T005 [US1] Button-to-progress, skeleton handoff, toggle squash, tab pill glide, toast stack
- [x] T006 [US1] Tests: click, Enter, Space, pending double-submit, hold early-release

## Phase 4: Shell (P1)
- [x] T007 [US1] Search expand, origin-aware palette, theme wipe, rail labels and 40px hits
- [x] T008 [US3] Command palette forgiving match

## Phase 5: US2 Page actions (P1)
- [x] T009 [US2] Screener primary Compare, sticky bar, forgiving search, recently viewed
- [x] T010 [US2] ETF detail sticky Add to basket; record recently viewed
- [x] T011 [US2] SIP Plan quota, charges, live weight preview, inline validation, sticky Create
- [x] T012 [US2] Settings live diff preview and sticky Validate

## Phase 6: US4 Polish (P2)
- [x] T013 [US4] Type size, heatmap 11px, `min-h-svh`, meta tags, no page sideways scroll, focus rings

## Phase 7: Verify
- [x] T014 Run Vitest, lint, typecheck, Playwright, axe; browser-check Overview, Screener, SIP Plan, Settings in dark and light
