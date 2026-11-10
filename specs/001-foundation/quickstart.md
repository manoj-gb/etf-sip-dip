# Quickstart: Foundation (target experience once implemented)

1. `copy .env.example .env` and set `APP_SECRET_KEY`, `ADMIN_PASSWORD`.
2. `docker compose up -d` (postgres, api, worker, web).
3. Open `http://localhost:8000/docs` (API) and the web UI Settings page.
4. `POST /api/v1/auth/login` with `{"password": "<ADMIN_PASSWORD>"}` (session cookie). Verify: `GET /api/v1/health` is ok; `GET /api/v1/jobs` lists jobs with next-run times.
5. Change `schedule.decision_window_start` to 15:05 via Settings; confirm `GET /api/v1/jobs` next-run updates within 60 s; check `GET /api/v1/audit?event_type=config.changed`.
6. Roll back via `POST /api/v1/config/versions/{id}/rollback`.
7. Run `pytest backend/tests` for unit and integration tests.

Validation scenarios mirror the acceptance scenarios in `spec.md`.
