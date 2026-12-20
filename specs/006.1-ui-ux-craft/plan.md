# Implementation Plan: UI/UX Craft and Console Polish

**Branch**: `006.1-ui-ux-craft` | **Spec**: [spec.md](spec.md)

## Summary
Add console-craft motion, safer confirms, and page-action UX on the 006 React shell. Tunable timings live in the existing `ui` config group.

## Technical Context
**Language/Version**: TypeScript 5, React 18, Python 3.12 | **Dependencies**: existing Vite, Tailwind, Radix, Vitest, Playwright, axe | **Storage**: `insider.ui.prefs` localStorage only | **Testing**: Vitest, Testing Library, Playwright, axe-core | **Target**: modern browsers | **Performance**: motion on transform/opacity; tables stay virtualised | **Scale**: shell + Overview, Screener, ETF detail, SIP Plan, Settings, Gallery

## Constitution Check
I Paper first: live enable still typed + hold. III Configurable: new `ui` keys. IV Test-first for new control logic. VII No new service or store. PASS.

## Project Structure
```text
specs/006.1-ui-ux-craft/
frontend/app/src/design-system/motion.ts
frontend/app/src/design-system/primitives/HoldToConfirm.tsx
frontend/app/src/design-system/primitives/OdometerNumber.tsx
frontend/app/src/lib/fuzzy.ts
frontend/app/src/lib/recentEtfs.ts
frontend/app/src/pages/page-kit.tsx  (StickyActionBar)
backend/app/config/models/__init__.py  (UiConfig keys)
config/config.yaml
docs/architecture/config-reference.md
```

## Decisions
- Motion defaults live in `motion.ts` and are overridden from `GET /config` `ui` when present.
- Hold-to-confirm wraps the existing ConfirmDialog confirm path; it does not replace typed live-mode confirmation.
- Forgiving search is a small edit-distance helper, not a new search service.
- Recently viewed is client-only.

## Complexity Tracking
None.
