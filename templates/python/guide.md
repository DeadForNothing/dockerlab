# Stack Guide: python

Modular Python stack (`FastAPI`, `Django`, APIs, and background workers) on pinned
`python:3.13.18-slim-bookworm` with `webserver: none` and a local `./src/.venv` owned by `1000:1000`.

## Quick Commands
```bash
dev create python my-api --mode fresh
dev create python my-api --db postgres
dev create python my-api --db none --mode empty
dev run my-api install
dev run my-api freeze
dev run my-api test
dev run my-api shell
```

## Key Practical Notes
- **Local virtualenv:** Packages live inside `./src/.venv` (no per-project image rebuilds) and survive `dev archive`.
- **Custom command (e.g. Django):** Set `APP_CMD` (and optional `WORKER_CMD`) in project root `.env`.
  Example: `APP_CMD=python manage.py runserver 0.0.0.0:8000`
- **Database drivers:** `dev sync` writes URL-encoded `DATABASE_URL` and `REDIS_URL` into `src/.env` (mode `0600`)
  while preserving `APP_SECRET`. For `--db postgres`, add `psycopg[binary]` (or `asyncpg`) to
  `src/requirements.txt` and run `dev run <name> install`.
- **Optional worker:** Enable `profiles: [worker]` in `dockerlab.yml`, then `dev sync <name> && dev restart <name>`.
