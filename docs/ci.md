# Pull request checks

Every pull request into `main` runs the workflow in `.github/workflows/ci.yml`. This private repository is on a GitHub plan that does not offer branch protection, so a direct push to `main` is not blocked. Keep changes on a branch and merge them through a pull request.

## Checks

| Job | What it does |
|---|---|
| Lint and tests | `ruff check`, `ruff format --check`, and `pytest -q` on Python 3.12. Uses in-memory storage. No Neon credentials. |
| Frontend syntax | `node --check` on every file under `frontend/src`. There is no frontend build yet. |
| Migrations | Starts Postgres 16, runs Alembic upgrade, downgrade, upgrade, then the two database tests. |
| Workflow lint | actionlint checks the workflow files. |
| Docker build | Builds `backend/Dockerfile`, then Trivy fails the job on a high or critical image vulnerability that already has a fix. |
| Secret and dependency scan | gitleaks on the git history, then `pip-audit` on the installed packages. The workflow grants `pull-requests: read` so gitleaks can list the pull request commits. |
| Conventional commits | Each commit on the pull request must look like `feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `chore: ...`, `refactor: ...`, `ci: ...`, `perf: ...`, or `build: ...`. GitHub's temporary `Merge <sha> into <sha>` commit is ignored. |

mypy is not a required check yet. `mypy app` currently reports errors, so making it required would block every pull request. Add it after those errors are fixed.

CI uses a throwaway Postgres inside the runner. It does not use `DATABASE_URL`, Angel keys, or any other value from `.env`.

## Branch protection

GitHub returned this for `main`: branch protection and rulesets need GitHub Pro, or the repository must be public. Until then, GitHub will accept a direct push to `main`. Do not push to `main`. Open a pull request and wait for the checks.

Dependabot is configured in `.github/dependabot.yml`. It opens weekly update pull requests for backend packages and GitHub Actions. Updates in each group arrive as one pull request. Those pull requests run the same CI.

## Run the same checks locally

## Run the same checks locally

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m ruff check app tests
.\.venv\Scripts\python.exe -m ruff format --check app tests
.\.venv\Scripts\python.exe -m pytest -q
```

From the repo root:

```powershell
Get-ChildItem frontend\src -Recurse -Filter *.js | ForEach-Object { node --check $_.FullName }
```
