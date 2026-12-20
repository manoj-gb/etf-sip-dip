# Feature Specification: UI/UX Craft and Console Polish

**Feature Branch**: `006.1-ui-ux-craft` | **Created**: 2026-12-20 | **Status**: Draft

**Input**: Apply console-craft patterns from five Instagram reels onto the 006 TradingView-style shell. Keep the existing look. Skip toy and ecommerce flourishes. Detailed mapping in [design.md](design.md) and [research.md](research.md).

## User Scenarios & Testing

### User Story 1 - Controls answer immediately and safely (P1)
Every button, toggle, tab, and confirm path does the same thing from pointer and keyboard, and risky actions cannot fire by accident.
**Why this priority**: A trading console that looks polished but double-submits or releases the kill switch on a slip is unsafe.
**Independent Test**: Exercise Gallery and shell controls with click, Enter, Space, disabled, pending, and hold-to-confirm.
**Acceptance**:
1. **Given** a pending action button, **When** the user clicks or presses Enter again, **Then** no second request is sent.
2. **Given** kill-switch release, **When** the hold ends early, **Then** the switch stays on.
3. **Given** a completed hold or typed live-mode phrase, **When** confirm succeeds, **Then** the action fires once.

### User Story 2 - Pages keep the primary action in reach (P1)
Screener, ETF detail, SIP Plan, and Settings show one primary action, keep it reachable, and show cost or diff before commit.
**Independent Test**: Open each page, change a value, and confirm the sticky bar, preview, and validation without leaving the page.
**Acceptance**:
1. **Given** selected screener rows, **Then** Compare is the primary action and Add to basket stays secondary.
2. **Given** a SIP draft, **Then** daily quota and estimated charges are visible before Create.
3. **Given** Settings edits, **Then** the diff preview updates as fields change.

### User Story 3 - Search and return paths forgive mistakes (P2)
Screener search, command palette, and recently viewed ETFs help the operator get back to a name quickly.
**Acceptance**:
1. **Given** a one-character typo in an ETF symbol, **Then** the intended ETF still appears.
2. **Given** an opened ETF detail, **When** the operator returns to Screener, **Then** that ETF is in Recently viewed.

### User Story 4 - Motion and polish stay readable (P2)
Craft motion explains state. Reduced motion keeps the same information. Text stays at least 11px. Focus rings stay visible.
**Acceptance**:
1. **Given** `prefers-reduced-motion`, **Then** values still update and no sliding motion is required to understand the result.
2. **Given** keyboard focus, **Then** every interactive control shows a visible ring.
3. **Given** a 390px viewport, **Then** the page does not scroll sideways.

### Edge Cases
- Hold-to-confirm interrupted by Escape or pointer leave cancels with no mutation.
- Recently viewed storage failure leaves the rest of Screener working.
- Empty, loading, error, and stale states remain as specified in 006.
- Charge estimate missing: show "charges unavailable" rather than a guessed total.

## Requirements
- **FR-001**: Motion durations, hold-confirm time, and recently-viewed limit live in typed `ui` config, not literals in components.
- **FR-002**: Hold-to-confirm is required to release the kill switch, enable live mode, and roll back config. Typed phrase from 006 still applies to live mode.
- **FR-003**: Action buttons keep 006 single-flight, pending, and idempotency behaviour. Pending uses button-to-progress, then returns to the idle label.
- **FR-004**: Loading skeletons hand off to content without a hard blank swap. Success uses a drawn check where a control itself reports completion.
- **FR-005**: Theme change wipes from the theme control. Tabs and segmented controls glide the active pill. Toggles squash subtly.
- **FR-006**: KPI numbers on Overview and StatCard roll changed digits. Reduced motion cross-fades in place.
- **FR-007**: Top-bar search expands from the search control. Menus and the command palette grow from their trigger.
- **FR-008**: Toasts stack; dismissing one collapses the pile. Saved-screen delete, if present, collapses the row.
- **FR-009**: Each of Screener, ETF detail, SIP Plan, and Settings has one primary button. Sticky action bars appear on narrow screens for those primary actions.
- **FR-010**: SIP Plan shows daily quota and estimated charges before create. Allocation weights preview as they are edited. Invalid weights show inline errors.
- **FR-011**: Screener and command-palette search tolerate a single-character typo or transposition on symbol and name.
- **FR-012**: Recently viewed ETFs persist in `insider.ui.prefs` and appear on Screener.
- **FR-013**: Collapsed rail icons keep a visible text label or an always-available tooltip plus accessible name. Hit targets are at least 40px on desktop.
- **FR-014**: No body text below 11px. Heatmap day numbers use the label size. Focus rings stay. Shell uses `min-h-svh`. Document has description and preview meta tags.
- **FR-015**: Automated tests cover click, keyboard, pending, hold-to-confirm, and the page flows in [checklists/testing.md](checklists/testing.md).

### Key Entities
Motion token, HoldConfirm, RecentEtf, UiPreferences, PageAction.

## Success Criteria
- **SC-001**: Every control in the testing checklist can be operated by pointer and keyboard and produces one action.
- **SC-002**: Accidental early release of hold-to-confirm never releases the kill switch in tests.
- **SC-003**: A mistyped ETF symbol one edit away from a real symbol still finds that ETF.
- **SC-004**: Automated accessibility scan reports 0 serious issues on Overview, Screener, SIP Plan, and Settings in dark and light.
- **SC-005**: Core pages still show first meaningful content (skeleton) in under 1 s on local network.

## Assumptions
- 006 tokens, shell, and pages stay the visual base. 006.1 does not restyle the console into a marketing site.
- Magnetic buttons, liquid heart, velocity tilt, avatar fan-out, carousel depth, headline text decode, and table drag-lift are out of scope.
- Address autocomplete is out of scope.
- Tip 10 of the second reel is unknown and out of scope.
- Recently viewed ETFs stay in the browser. No new database table.
- Paper mode remains the default. Live enable stays gated by the 006 typed confirmation plus hold-to-confirm.
