# Tasks: UI Design System

## Phase 1: Setup
- [x] T001 Vite + React + TS + Tailwind + Vitest + Playwright in `frontend/app/`; nginx `/app/`; CI frontend job (Storybook added in Phase 4)
- [x] T002 [P] `design-system/tokens.ts` and Tailwind preset from design.md section 1
- [x] T003 [P] `lib/format.ts` (INR grouping, lakh/crore, IST) with unit tests

## Phase 2: Foundational
- [x] T004 API client generation from OpenAPI specs; TanStack Query provider
- [x] T005 App shell: rail, top bar (mode badge, market status, kill switch, clock), routing, command palette

## Phase 3: US1 Components (P1)
- [x] T006 [P] [US1] Primitives (Button, Input, NumberInput, Select, Tabs, Badge, Modal, Toast, Skeleton, EmptyState, ErrorState) with stories
- [x] T007 [P] [US1] Data display (StatCard, DataTable w/ virtualisation + CSV, FilterBar, Timeline, Diff)
- [x] T008 [P] [US1] Charts (PriceChart, Sparkline, EquityCurve, Heatmap calendar, ConfusionMatrix, CalibrationCurve, Gauge)

## Phase 4: US2 Navigation (P1)
- [x] T009 [US2] Route skeletons for all pages with locked Strategy Lab state

## Phase 5: US3 Accessibility (P2)
- [x] T010 [P] [US3] axe tests in Storybook/Playwright; "View as table" for charts
- [x] T011 [US3] Keyboard navigation for tables and filters

## Phase 6: US4 Safety (P2)
- [x] T012 [US4] ConfirmDialog + typed-confirmation component; live/kill-switch persistent badges; 401 SignInDialog

## Phase 7: Polish
- [x] T013 Schema-driven `ConfigField` renderer (fixture JSON schema ready; binds to `/api/v1/config/schema` once backend exposes it)
- [x] T014 Page implementations follow each feature's tasks (002, 003, 004, 005, 008)
