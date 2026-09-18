# AuroraInt — Hands Off

Read this before starting, stopping, or recreating anything in this repo. Multiple Claude Code
sessions have been active here concurrently (see `.claude/HANDOFF.md`) — this file exists to stop
them from colliding. If you're a session picking up work here, check this file first.

## Do not touch

- **The running Docker Compose stack** — `auroraint-postgres-1`, `auroraint-backend-1`,
  `auroraint-frontend-1`. Verified live as of 2026-09-16 (21h+ uptime). Do **not** run
  `docker compose down`, do **not** start a second, native (non-Docker) `uvicorn`/`npm start`
  against this same repo — the backend's tick loop writes to Postgres every
  `SNAPSHOT_INTERVAL_SECONDS` (50s default); a second instance would double-write `snapshots`.
  Confirmed no native `uvicorn`/`npm` processes are running on the host — everything live is
  inside these three containers.
- **`docker-compose.override.yml`** (gitignored, local-only) — remaps postgres to host `5433`
  and backend to host `8001` (frontend stays on `3000`). This exists because host ports
  `5432`/`8000` are already held by an *unrelated* sibling project's containers
  (`backend-db-1` / `backend-app-1`, image `postgres:16`, project name `backend` — not
  AuroraInt, not something this repo should stop). Deleting or editing the override will break
  the running stack or reintroduce the port conflict. Correction to `.claude/HANDOFF.md`: there
  is no native Homebrew Postgres involved here — what it observed was this Docker stack.
- **`.env`** (root, gitignored) — `CLAUDE_API_KEY` is already set to a real key. Don't overwrite,
  regenerate, or print it.
- **Uncommitted working-tree changes** (`git status` shows them) — don't discard or blindly
  commit without review:
  - `CLAUDE.md` (new, root) — generated via `/init`.
  - `.gitignore` — one line added (ignoring `docker-compose.override.yml`).
  - ~22 frontend files (`App.js`, `components/ui/*`, `components/pages/*`) — a UI
    vibrancy/contrast pass (brighter borders, higher-contrast text, richer panel backgrounds,
    brighter chart colors). Verified compiling clean via the running frontend container's
    hot-reload logs.

## Safe to do

- Read/inspect anything.
- `make logs`, `make ps`, `make health`, `curl localhost:8001/api/health` — read-only checks.
- Normal file edits elsewhere in the repo, as long as you don't restart the stack in a way that
  conflicts with what's above.

## If you need to restart the stack

Confirm with whoever's running the other session first if you can (there's no reliable way to
detect a live Claude Code session automatically). At minimum, re-check `docker compose ps` and
`git status` immediately before acting, in case this file is stale.
