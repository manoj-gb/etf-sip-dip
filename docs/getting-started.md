# Getting started

How to run the foundation API on this machine and open Swagger. `http://localhost:5173` is the ETF screener. Other product pages are not built yet.

You need Python 3.12 and Docker. Commands below are PowerShell, run from the repo root unless a step says otherwise.

## 1. Secrets

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set `APP_SECRET_KEY` and `ADMIN_PASSWORD`. Leave the other secret lines empty until you want that channel.

`.env` is gitignored. Do not commit it.

| Variable | What it does |
|---|---|
| `APP_SECRET_KEY` | Signs session cookies and encrypts stored secrets. |
| `ADMIN_PASSWORD` | Password for `POST /api/v1/auth/login`. |
| `STORAGE` | `postgres` keeps data. `memory` keeps it in the process and drops it on exit. |
| `CONFIG_DIR` | Folder that holds `config.yaml`. Default `config` is the repo `config/` folder when you start from the repo root. |
| `DATABASE_URL` | Async Postgres URL for the API and worker (`asyncpg`). |
| `DATABASE_URL_SYNC` | Sync Postgres URL for Alembic migrations (`psycopg`). Same database, different driver. |
| `DISCORD_WEBHOOK_URL` | Discord channel webhook. Empty means Discord sends nothing. |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Telegram alerts. Both must be set or Telegram sends nothing. |

Docker Compose reads the repo-root `.env` and injects it. A process started inside `backend/` looks for `backend/.env`, which is a different file. Start local Python from the repo root, as in the commands below, so the repo `.env` is the one that loads.

## 2. Start everything with Docker

This is the normal way. It starts the API, the worker, and the placeholder page. Postgres is Neon via `DATABASE_URL` in `.env` (the local Postgres service in `docker-compose.yml` is commented out).

```powershell
docker compose up -d --build
```

| URL | What you get |
|---|---|
| http://localhost:8000/docs | Swagger UI |
| http://localhost:8000/redoc | Same API in the other docs layout |
| http://localhost:8000/openapi.json | Raw OpenAPI spec |
| http://localhost:5173 | ETF screener. Log in with `ADMIN_PASSWORD`. The page proxies `/api` to the API, so the session cookie stays on this host. |

Stop it with `docker compose down`. That keeps the database volume. `docker compose down -v` deletes the database volume too.

## 3. Use Swagger

1. Open http://localhost:8000/docs.
2. Open `POST /api/v1/auth/login`, choose Try it out, and send:

```json
{"password": "<the ADMIN_PASSWORD from .env>"}
```

3. Call the other routes. The login response sets an HttpOnly cookie named `insider_session`, and later Try it out calls on this same host send it.
4. `GET /api/v1/health`, `GET /api/v1/health/live`, and `GET /api/v1/health/ready` do not need a login.

Useful review routes after login:

| Route | What it shows |
|---|---|
| `GET /api/v1/config` | The config that is actually in effect. |
| `GET /api/v1/jobs` | Scheduled jobs and next run times. |
| `GET /api/v1/calendar?month=2026-11` | Each day in that month, with `is_trading_day`. |
| `GET /api/v1/audit` | Append-only audit events. |

If login returns 401, the password does not match the `ADMIN_PASSWORD` of the process that is running.

## 4. API only, no Docker

Use this when you want Swagger without Postgres. Nothing is saved after the process exits.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
cd ..
$env:PYTHONPATH = "backend"
$env:STORAGE = "memory"
$env:CONFIG_DIR = "$pwd\config"
backend\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Because `STORAGE=memory` replaces the `.env` value for this process, the login password is still `ADMIN_PASSWORD` from the repo `.env` only if that file loaded. Starting from the repo root does that. If `.env` has no `ADMIN_PASSWORD`, the password is `dev-only-change-me`.

Open http://127.0.0.1:8000/docs.

To use Postgres from the same local process:

```powershell
docker compose up -d postgres
$env:PYTHONPATH = "backend"
$env:STORAGE = "postgres"
$env:CONFIG_DIR = "$pwd\config"
$env:DATABASE_URL = "postgresql+asyncpg://insider:insider@localhost:5432/insider"
$env:DATABASE_URL_SYNC = "postgresql+psycopg://insider:insider@localhost:5432/insider"
backend\.venv\Scripts\python -m alembic -c backend\alembic.ini upgrade head
backend\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The worker is separate. Docker Compose starts it. Locally, in another terminal from the repo root, with the same `STORAGE`, `CONFIG_DIR`, and database variables:

```powershell
$env:PYTHONPATH = "backend"
backend\.venv\Scripts\python -m app.worker.main
```

Only one worker holds the Postgres leader lock, so a second worker stays idle.

## 5. Tests

From `backend`, after the venv install above:

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m ruff check app tests
```

The Postgres tests stay skipped until the database is up and you opt in:

```powershell
docker compose up -d postgres
$env:RUN_DB_TESTS = "1"
$env:DATABASE_URL = "postgresql+asyncpg://insider:insider@localhost:5432/insider"
$env:DATABASE_URL_SYNC = "postgresql+psycopg://insider:insider@localhost:5432/insider"
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m pytest -q
```

Run that block from `backend`.

## 6. Discord alerts

1. In Discord, open the channel, then Integrations, then Webhooks, and copy the webhook URL.
2. Put it in the repo-root `.env` as `DISCORD_WEBHOOK_URL`.
3. Restart the API and the worker. `config/config.yaml` already lists `discord` under `notifications.channels`.

An empty webhook means the Discord sender returns without calling Discord. Telegram works the same way: both token and chat id must be set, then restart.

## 7. Pull request checks

Pushes and pull requests run `.github/workflows/ci.yml`. The jobs, and the one-time GitHub branch protection setup, are in [ci.md](ci.md). CI does not read `.env`.

## 8. What is running

- The API serves `/api/v1` and Swagger.
- The worker runs the clock jobs. With no worker, Swagger still works and jobs do not fire.
- Config that is not a secret lives in `config/config.yaml`. Each key has a comment. Secrets stay in `.env`.
- Orders go through the paper broker. Live broker calls are not implemented.
