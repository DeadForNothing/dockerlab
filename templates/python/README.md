# DockerLab Python Template

[English](#english) | [فارسی](#فارسی)

---

# English

Modular Python template (FastAPI, Django, APIs, background workers) running on pinned **`python:3.13.18-slim-bookworm`**. Packages live inside per-project **`./src/.venv`** (owned by `HOST_UID:HOST_GID` `1000:1000`) — no custom image per project.

Default: `webserver: none`, primary port `8000` bound to `127.0.0.1`.

## Create a New Project (`v2.0.0`)
```bash
dev create python my-api --mode fresh
dev create python my-pg --db postgres
dev create python my-pg17 --db postgres --db-version 17.12-alpine
dev create python my-svc --db none
dev create python my-existing --mode empty
```
- **PostgreSQL note:** When `--db postgres` is used, `DATABASE_URL=postgresql://...` is written to `src/.env`. Add `psycopg[binary]` (or `asyncpg`) to `src/requirements.txt` and run `dev run my-pg install`.

## Packages, Worker Profile & Custom Command
```bash
dev run my-api install     # pip install -r requirements.txt into ./src/.venv
dev run my-api freeze      # freeze installed packages
```
Enable the optional `worker` profile in `dockerlab.yml` (`profiles: [worker]`) and apply with `dev sync my-api && dev restart my-api`.
Override `APP_CMD` / `WORKER_CMD` in root `.env` (e.g., `APP_CMD=python manage.py runserver 0.0.0.0:8000`).

## Safety & `.env` Sync
- `dev sync` updates only infra keys (`DB_*`, `REDIS_*`, URL-encoded `DATABASE_URL` / `REDIS_URL`) in `src/.env`, preserving `APP_SECRET` and custom keys.
- `dev archive my-api --dump-db` keeps `src/` and `src/.venv/` intact (and preserves `local-db` volume if used).
- NEVER run `docker compose down -v`.
- **Adopt (`v2.1.0`):** Supports `SOURCE_DIR` (`dev adopt`), auto-detects `pyproject.toml`/`requirements.txt`/`manage.py`/`Pipfile`, and inspects without printing secrets.

---

<div dir="rtl" align="right">

# فارسی

قالب ماژولار Python (مناسب FastAPI، Django و Workerها) روی ایمیج رسمی پین‌شده **`python:3.13.18-slim-bookworm`**. پکیج‌ها داخل محیط مجازی محلی **`./src/.venv`** (مالکیت `1000:1000`) نگهداری می‌شوند.

پیش‌فرض: `webserver: none` و پورت `8000` متصل فقط به `127.0.0.1`.

## ساخت پروژه جدید (`v2.0.0`)

- پروژه جدید: `dev create python my-api --mode fresh`
- با PostgreSQL مشترک یا `local-db`: `dev create python my-pg --db postgres` یا `--db-version 17.12-alpine`
- بدون دیتابیس: `dev create python my-svc --db none`
- کلون سورس آماده: `dev create python my-existing --mode empty`

> برای اتصال به PostgreSQL، درایور `psycopg[binary]` (یا `asyncpg`) را به `src/requirements.txt` اضافه کرده و `dev run my-pg install` بزنید.

## مدیریت پکیج‌ها و پروفایل `worker`

- نصب پکیج‌ها: `dev run my-api install` و `dev run my-api freeze`
- فعال‌سازی Worker: افزودن `profiles: [worker]` در `dockerlab.yml` و اجرای `dev sync my-api && dev restart my-api`
- سفارشی‌سازی دستور اجرا (مثل Django): تنظیم `APP_CMD` / `WORKER_CMD` در `.env` ریشه پروژه

## ایمنی

- `dev sync` مقدار `APP_SECRET` و کلیدهای سفارشی را در `src/.env` حفظ می‌کند.
- `dev archive` پوشه `src/.venv/` و Volume اختصاصی `local-db` را حفظ می‌کند.
- هرگز `docker compose down -v` اجرا نکنید.
- **اتصال پروژه موجود (`v2.1.0`):** پشتیبانی از `SOURCE_DIR` و تشخیص خودکار `pyproject.toml`/`requirements.txt`/`manage.py`/`Pipfile` در `dev adopt`.

</div>
