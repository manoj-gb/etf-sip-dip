# Quickstart: UI/UX Craft (`frontend/app`)

1. Start API and UI as in [docs/getting-started.md](../../docs/getting-started.md). React dev server:
   ```bash
   cd frontend/app
   npm run dev
   ```
   Open `http://localhost:5174/app/`.
2. Review craft in Gallery (`/app/gallery`) and Action Demo (`/app/playground`).
3. Check page actions:
   - `/app/overview` KPI numbers
   - `/app/screener` search typo, recently viewed, Compare primary
   - `/app/screener/NIFTYBEES` Add to basket
   - `/app/sip-plan` quota, charges, inline weight errors
   - `/app/settings` live diff and hold-to-confirm on live enable / rollback
4. Hold the kill-switch release control; release early and confirm it stays on.
5. Verify:
   ```bash
   npm run format:check
   npm run lint
   npm run typecheck
   npm test
   npm run test:e2e
   ```
6. Backend config keys:
   ```bash
   cd backend
   .\.venv\Scripts\python -m pytest -q tests/unit -k ui
   ```
