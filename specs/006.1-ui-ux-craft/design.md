# UI/UX Craft Design

Visual base remains [006 design.md](../006-ui-design-system/design.md). This file adds motion, confirm, and page-action rules.

## 1. Motion tokens

Durations come from `ui` config, with these defaults:

| Token | Default | Use |
|---|---|---|
| `ui.motion_fast_ms` | 150 | Hover, press, colour |
| `ui.motion_base_ms` | 220 | Tabs, menus, toasts, skeleton handoff |
| `ui.motion_slow_ms` | 340 | Number odometer, theme wipe |
| `ui.hold_confirm_ms` | 900 | Hold-to-confirm fill |
| `ui.recent_etf_limit` | 6 | Recently viewed ETF count |

Easing: enter `cubic-bezier(0.32, 0.72, 0, 1)`; move in place `cubic-bezier(0.77, 0, 0.175, 1)`. Never ease-in.

`prefers-reduced-motion`: same end state, fades and colour only. Spinners and hold-progress may keep moving because a frozen progress indicator looks hung.

Animate `transform`, `opacity`, and colour. Do not animate width, height, top, or left.

## 2. Confirm and buttons

- Kill-switch release, live-mode enable, and config rollback use HoldToConfirm inside the existing ConfirmDialog.
- Live mode still requires typing `ENABLE LIVE` before the hold control enables.
- Early release drains the fill and does not confirm.
- Keyboard: focus the hold control, hold Space or Enter for `hold_confirm_ms`.
- Action buttons keep width lock, `aria-busy`, and single-flight from 006. The idle label crossfades to a progress fill, then back.

## 3. Component craft

- Toggle: thumb stretches slightly while travelling, then lands round. Reduced motion: translate only.
- Tabs / segmented / theme group: active pill glides; front edge leads.
- Skeleton: shimmer reveals content; reserved height matches the result.
- StatCard / Overview KPIs: changed digits roll; tabular nums; reduced motion cross-fades.
- Toast: newest on top; older toasts compress; dismiss collapses the stack as a group fade.
- Search: top-bar control expands into the field; Escape collapses it and returns focus.
- Menus / palette: scale from the trigger, not from nowhere.
- Theme: wipe originates at the theme control.

## 4. Page actions

| Page | Primary | Sticky on narrow | Preview |
|---|---|---|---|
| Overview | Open SIP Plan | no | KPI odometer |
| Screener | Compare | Compare + Add to basket | Recently viewed + forgiving search |
| ETF detail | Add to basket | Add to basket | Day change and premium stay visible |
| SIP Plan | Create draft | Create draft | Daily quota, charges, weight sum |
| Settings | Validate changes | Validate changes | Live diff as fields change |

One filled primary button per page. Other actions stay secondary or ghost.

## 5. Polish

- Alignment: rail, top bar, and page header share the same left edge in the content column.
- Type: nothing below 11px. Heatmap day numbers use `text-label`.
- Icons in the collapsed rail show a tooltip with the page name; accessible name stays.
- Urgency uses words (`KILL SWITCH ON`, `LIVE`) plus colour.
- Shell `min-h-svh`. Tables may scroll horizontally; the page itself must not.
- `index.html` description and Open Graph tags for the console.
- Focus ring remains 2px accent.

## 6. Out of scope motion

Magnetic hover, liquid heart, velocity tilt, avatar fan-out, carousel depth, headline scramble, drag-lift on virtualised tables.
