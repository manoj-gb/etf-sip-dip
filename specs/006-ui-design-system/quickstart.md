# Quickstart: UI Design System (target)

1. `cd frontend && npm install && npm run storybook` to review every component state.
2. `npm run dev` for the app against the API at `VITE_API_BASE_URL`.
3. Verify: top bar shows PAPER badge, market status, clock in IST; Settings renders forms from `/api/v1/config/schema`.
4. `npm run test` (Vitest), `npm run test:e2e` (Playwright + axe) must report 0 serious a11y issues.
