# DockerLab Go Template

[English](#english) | [فارسی](#فارسی)

---

# English

Modular Go template live-tested end-to-end on pinned **`golang:1.27.5-alpine`** with shared mod/build cache volumes (`1000:1000`), PostgreSQL 18 shared or PostgreSQL 17 isolated `local-db`, and `pg_dump`/`psql` snapshot/archive support.

## Create a New Project (`v2.0.0`)
```bash
dev create go my-go-api                                     # default: shared mariadb
dev create go my-go-pg --db postgres                        # shared PostgreSQL 18 + DATABASE_URL
dev create go my-go-pg17 --db postgres --db-version 17.12-alpine  # isolated local-db (mount: /var/lib/postgresql/data)
dev create go my-go-none --db none
dev create go my-go-existing --mode empty
```

## Hooks & Shared Cache Volumes
```bash
dev run my-go-api tidy
dev run my-go-api build
dev run my-go-api test
dev run my-go-api shell
```
Shared cache volumes (ownership `1000:1000` initialized automatically by `adapter.sh`):
- `dockerlab_go_mod_cache` → `/go-cache/pkg/mod`
- `dockerlab_go_build_cache` → `/go-cache/build`

## Hot-Reload (`air`) & Optional `worker` Profile
- Install `air` into the shared cache volume and set `APP_CMD=go run github.com/air-verse/air@latest` in root `.env`, then `dev restart my-go-api`.
- Enable the optional `worker` profile in `dockerlab.yml` (`profiles: [worker]`) and run `dev sync my-go-api && dev restart my-go-api`.
- **Safety:** NEVER run `docker compose down -v`.
- **Adopt (`v2.1.0`):** Supports `SOURCE_DIR` (`dev adopt`), detects `go.mod`, and reads module/Go version hints via `inspect`.

---

<div dir="rtl" align="right">

# فارسی

قالب ماژولار Go تست‌شده زنده End-to-End روی **`golang:1.27.5-alpine`** همراه Volumeهای کش مشترک (`1000:1000`)، پشتیبانی از PostgreSQL 18 مشترک و PostgreSQL 17 ایزوله (`local-db`) و بکاپ/بازیابی `pg_dump`/`psql`.

## ساخت پروژه جدید (`v2.0.0`)

- پیش‌فرض (`mariadb` مشترک): `dev create go my-go-api`
- PostgreSQL 18 مشترک: `dev create go my-go-pg --db postgres`
- PostgreSQL 17 ایزوله (`local-db` روی مسیر `/var/lib/postgresql/data`): `dev create go my-go-pg17 --db postgres --db-version 17.12-alpine`
- بدون دیتابیس یا خالی: `--db none` / `--mode empty`

## هوک‌ها و کش مشترک

- هوک‌ها: `tidy`، `build`، `test` و `shell` (`dev run my-go-api <hook>`).
- Volumeهای کش مشترک با مالکیت خودکار `1000:1000`:
  - `dockerlab_go_mod_cache` → `/go-cache/pkg/mod`
  - `dockerlab_go_build_cache` → `/go-cache/build`

## Hot-reload و پروفایل `worker`

- برای Hot-reload مقدار `APP_CMD=go run github.com/air-verse/air@latest` را در `.env` ریشه تنظیم و `dev restart` بزنید.
- برای پردازشگر پس‌زمینه، `profiles: [worker]` را در `dockerlab.yml` اضافه کنید و `dev sync && dev restart` اجرا نمایید.
- هرگز `docker compose down -v` اجرا نکنید.
- **اتصال پروژه موجود (`v2.1.0`):** پشتیبانی از `SOURCE_DIR` و تشخیص `go.mod` همراه استخراج نام ماژول و نسخه Go در `dev adopt`.

</div>
