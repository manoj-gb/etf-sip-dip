# Feature Specification: UI Design System and Shell

**Feature Branch**: `006-ui-design-system` | **Created**: 2026-11-10 | **Status**: Draft

**Input**: Dark TradingView-style interface reused as look only from the trade agent; consistent tokens, components, accessibility, and all page designs. Detailed visuals in [design.md](design.md).

## User Scenarios & Testing

### User Story 1 - Consistent, readable console (P1)
Every page shares shell, tokens and number formatting.
**Independent Test**: Render the component gallery; all components show default, hover, focus, disabled, loading, error states.
**Acceptance**: 1. **Given** any page, **Then** top bar shows mode badge, market status and kill switch. 2. **Given** INR values, **Then** Indian grouping and lakh/crore compaction are used.

### User Story 2 - Navigate all modules (P1)
**Acceptance**: 1. **Given** the rail, **Then** each page in the navigation map is reachable in <= 2 clicks. 2. **Given** Strategy Lab locked, **Then** it shows progress to unlock instead of a blank page.

### User Story 3 - Accessible and keyboard-friendly (P2)
**Acceptance**: 1. **Given** a chart, **Then** a "View as table" alternative exists. 2. **Given** only a keyboard, **Then** tables, filters and forms are operable and focus is visible. 3. **Given** gains/losses, **Then** sign and arrow accompany colour.

### User Story 4 - Safe handling of risky actions (P2)
**Acceptance**: 1. Live-mode enable, rollback and kill-switch release require explicit confirmation. 2. In live mode a persistent badge is visible on every page.

### Edge Cases
- Very long ETF names truncate with tooltip; tables with 100+ rows virtualise.
- Narrow screens: rail collapses; tables scroll horizontally with sticky first column.
- Stale data: banner with last-updated time.

## Requirements
- **FR-001**: Define tokens (colour, type, spacing, radius) as a single source consumed by Tailwind and charts.
- **FR-002**: Provide the component inventory in design.md section 2.
- **FR-003**: Every data view implements loading, empty and error states.
- **FR-004**: Meet WCAG 2.1 AA contrast and keyboard requirements.
- **FR-005**: Schema-driven ConfigField form rendering from backend config schema (no hardcoded forms per key).
- **FR-006**: Wireframes exist for every page in the navigation map.
- **FR-007**: Command palette and global search.
- **FR-008**: Dark theme is the default and the design priority; a light theme is supported with a Dark / Light / System toggle. Both meet FR-004.
- **FR-009**: Every action that calls the backend is single-flight (repeat clicks while pending send no second request), shows a pending state, sends an idempotency key for mutations, and never presents pre-mutation data as final (updating marker, stale banner on refetch failure).
- **FR-010**: Automated UI tests (Vitest, Storybook interaction, Playwright, axe) run in CI on every pull request.

### Key Entities
Design token, Component, Page layout, UI state.

## Success Criteria
- **SC-001**: All text meets 4.5:1 contrast; automated accessibility scan reports 0 serious issues.
- **SC-002**: A new page can be built from existing components without new tokens in > 90% of cases.
- **SC-003**: Core pages load first meaningful content (skeleton) in under 1 s on local network.

## Assumptions
- Desktop-first, usable on tablet/mobile for monitoring.
- Dark default; light theme added in v1 through semantic tokens with a dark and a light value each.
- The React app lives in `frontend/app/` and is served at `/app/`; legacy vanilla pages are ported and removed in later passes (strangler migration).
- Charts use lightweight-charts and Recharts.
