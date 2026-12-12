# Implementation Plan: UI Design System and Shell

**Branch**: `006-ui-design-system` | **Spec**: [spec.md](spec.md)

## Summary
React component library and app shell built from design tokens; pages assembled per design.md.

## Technical Context
**Language/Version**: TypeScript 5, React 18 | **Dependencies**: Vite, Tailwind, TanStack Query, React Router 7, lightweight-charts 5, Recharts, Radix UI primitives (accessible), react-hook-form + zod, Storybook | **Storage**: n/a | **Testing**: Vitest, Testing Library, Playwright, axe-core | **Target**: modern browsers | **Performance**: virtualised tables (TanStack Virtual), code-split per page | **Scale**: ~10 pages, ~50 components

## Constitution Check
III Configurable: forms are schema-driven from backend. VII Simplicity: Radix + Tailwind, no heavy UI kit. Test: axe + Storybook interaction tests. PASS.

## Project Structure
```text
frontend/app/   (React app, served at /app/; legacy vanilla pages stay in frontend/src until ported)
  e2e/ (Playwright)
frontend/app/src/
  design-system/ tokens.ts, tailwind.preset.ts, primitives/, data/, charts/, domain/
  app/ shell/, routes.tsx, providers.tsx
  pages/ overview/ screener/ sip-plan/ journal/ ledger/ model-lab/ backtests/ strategy-lab/ settings/
  api/ client.ts (generated from OpenAPI), hooks/
  lib/ format.ts (INR, lakh/crore, IST), a11y.ts
frontend/.storybook/
```

## Decisions
- Tokens in `tokens.ts`, exported to Tailwind preset and chart themes (single source).
- API client generated from each feature's `contracts/openapi.yaml` (openapi-typescript).
- Server state via TanStack Query; no global store beyond UI prefs.
- ConfigField renders from JSON Schema exposed by `GET /api/v1/config/schema` (add to 001 contract during implementation).

## Complexity Tracking
None.
