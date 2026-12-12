# Quickstart: UI Design System (`frontend/app`)

1. Install dependencies:
   ```bash
   cd frontend/app
   npm install
   ```
2. Run the React app locally (served at `/app/`):
   ```bash
   npm run dev
   ```
   Open `http://localhost:5173/app/` (Token preview), `/app/gallery` (5,000-row virtualised table + charts), `/app/playground` (async action contract demo), `/app/strategy-lab` (locked progress state), and `/app/settings` (schema-driven `ConfigField` + typed live-mode confirmation).
3. Review isolated component states in Storybook:
   ```bash
   npm run storybook
   ```
4. Verify formatting, lint, types, unit tests, builds, and Playwright + `axe-core` E2E (dark, light, and mobile 390px):
   ```bash
   npm run format:check
   npm run lint
   npm run typecheck
   npm test
   npm run build
   npm run build-storybook
   npm run test:e2e
   ```
5. Optional live full-stack smoke test against a running INSIDER API + Postgres stack:
   ```bash
   E2E_LIVE=1 E2E_PASSWORD=<ADMIN_PASSWORD> npm run test:e2e
   ```
