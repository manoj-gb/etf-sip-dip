# Pull request checks

Every pull request into `main` runs the workflow in `.github/workflows/ci.yml`. Merge stays blocked until the required checks pass. Turn that on once, in GitHub.

## Checks

| Job | What it does |
|---|---|
| Lint and tests | `ruff check app tests` and `pytest -q` on Python 3.12. Uses in-memory storage. No Neon credentials. |
| Frontend syntax | `node --check` on every file under `frontend/src`. There is no frontend build yet. |
| Migrations | Starts Postgres 16, runs Alembic upgrade, downgrade, upgrade, then the two database tests. |
| Docker build | Builds `backend/Dockerfile`. |
| Secret and dependency scan | gitleaks on the git history, then `pip-audit` on the installed packages. The workflow grants `pull-requests: read` so gitleaks can list the pull request commits. |
| Conventional commits | Each commit on the pull request must look like `feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `chore: ...`, `refactor: ...`, `ci: ...`, `perf: ...`, or `build: ...`. GitHub's temporary `Merge <sha> into <sha>` commit is ignored. |

mypy is not a required check yet. `mypy app` currently reports errors, so making it required would block every pull request. Add it after those errors are fixed.

CI uses a throwaway Postgres inside the runner. It does not use `DATABASE_URL`, Angel keys, or any other value from `.env`.

## Turn on branch protection

Do this after the first pull request has run, so the check names exist.

1. Open the repo on GitHub: `manoj-gb/etf-sip-dip`.
2. Settings, then Branches, then Add branch protection rule.
3. Branch name pattern: `main`.
4. Enable **Require a pull request before merging**.
5. Enable **Require status checks to pass before merging** and **Require branches to be up to date before merging**.
6. Select these checks:
   - Lint and tests
   - Frontend syntax
   - Migrations
   - Docker build
   - Secret and dependency scan
   - Conventional commits
7. Enable **Do not allow bypassing the above settings**.
8. Disable force pushes and deletions on `main`.
9. Save.

Pull request #1 still has two commit subjects that are not conventional commits. The check keeps failing until those subjects are rewritten. New commits should use the conventional form.

## Run the same checks locally

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m ruff check app tests
.\.venv\Scripts\python.exe -m pytest -q
```

From the repo root:

```powershell
Get-ChildItem frontend\src -Recurse -Filter *.js | ForEach-Object { node --check $_.FullName }
```
