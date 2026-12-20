# Testing Checklist: UI/UX Craft

**Purpose**: Prove controls work, not only that they look finished.
**Feature**: [spec.md](../spec.md)

## Buttons and keys
- [ ] Primary, secondary, ghost, danger, and icon buttons fire once on click
- [ ] Enter and Space fire the same action as click
- [ ] Disabled buttons ignore click, Enter, and Space
- [ ] Pending buttons ignore repeat click, Enter, and Space
- [ ] Pending sets `aria-busy` and keeps layout width stable
- [ ] Focus stays on the control after click
- [ ] Focus ring is visible on keyboard focus

## Hold-to-confirm
- [ ] Early release does not release the kill switch
- [ ] Early release does not enable live mode or roll back config
- [ ] Completing the hold fires once
- [ ] Escape / Cancel closes with no mutation
- [ ] Keyboard hold can complete confirm
- [ ] Live mode still requires `ENABLE LIVE` before hold is enabled

## Page flows
- [ ] Overview KPI values render and update
- [ ] Screener Compare stays disabled until 2-4 rows are selected
- [ ] Screener Add to basket stays disabled with zero rows
- [ ] Screener search finds a one-character typo
- [ ] Opening an ETF adds it to Recently viewed
- [ ] ETF detail Add to basket is the primary action
- [ ] SIP Plan shows daily quota and charges before create
- [ ] SIP Plan blocks create when weights do not sum to 1
- [ ] Settings diff preview updates while editing
- [ ] Theme Dark / Light / System still switches
- [ ] Command palette opens with Ctrl+K and matches a mistyped page name

## States and viewports
- [ ] Loading, empty, and error states still work on Overview and Screener
- [ ] Reduced motion still reaches the same end state
- [ ] Dark and light both pass
- [ ] 390px width: sticky actions usable, page does not scroll sideways
- [ ] axe reports 0 serious issues on Overview, Screener, SIP Plan, Settings

## Commands
From `frontend/app`: `npm test`, `npm run lint`, `npm run typecheck`, `npm run test:e2e`
