# Backend

## Running tests

Some tests (e.g. `test_history_repository.py`) hit a real Postgres using the `DB_*` env vars, with
migrations applied first. Locally, `make dev` provides that DB on `localhost:5432`; CI
(`.github/workflows/ci.yml`) uses a `postgres:16` service, runs `alembic upgrade head`, then `pytest`.

**Gotcha:** a Homebrew Postgres may also listen on host `localhost:5432` and shadow the Docker one, so
host-run `pytest`/`alembic` can silently hit that separate database (check with
`select inet_server_addr(), version()`). Migrations for the Docker DB run in the container on boot, and the
image must be rebuilt (`docker compose up -d --build backend`) to pick up new migration files or new
requirements — only `app/` is mounted.

There is no `conftest.py`/`pytest.ini`; async tests opt in with `pytestmark = pytest.mark.asyncio`.
