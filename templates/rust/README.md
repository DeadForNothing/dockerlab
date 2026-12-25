# DockerLab Rust Template

[English](#english) | [فارسی](#فارسی)

---

# English

Modular Rust template live-tested end-to-end on pinned **`rust:1.100.1-bookworm`** with shared Cargo cache (`1000:1000`), isolated per-project `src/target/`, and the `clean-target` hook to reclaim gigabytes before archiving.

## Create a New Project (`v2.0.0`)
```bash
dev create rust my-rust-api                                  # default: shared mariadb
dev create rust my-rust-pg --db postgres                     # shared PostgreSQL 18
dev create rust my-rust-pg17 --db postgres --db-version 17.12-alpine  # isolated local-db
dev create rust my-rust-none --db none
dev create rust my-rust-existing --mode empty
```

## Hooks & SSD Space Savings
```bash
dev run my-rust-api check
dev run my-rust-api build
dev run my-rust-api test
dev run my-rust-api clean-target   # safely clears only ./src/target/
dev run my-rust-api shell
```
- **`CARGO_HOME=/cargo-cache`** uses the shared `dockerlab_cargo_cache` volume (`1000:1000`).
- **`CARGO_TARGET_DIR=/app/target`** stays per-project inside `./src/target/` (gitignored).
- Before archiving:
  ```bash
  dev run my-rust-api clean-target
  dev archive my-rust-api --dump-db
  ```

## Native Dependencies, Hot-Reload & `worker` Profile
- `rust:1.100.1-bookworm` includes `buildpack-deps` (`gcc`/`build-essential`). If crates need extra libs (e.g., `pkg-config`, `libssl-dev`), build one shared `dockerlab/rust:stable` image rather than per-project images.
- Set `APP_CMD=cargo watch -x run` in root `.env` for hot-reload, or enable `profiles: [worker]` in `dockerlab.yml` (`WORKER_CMD` in `.env`).
- **Safety:** NEVER run `docker compose down -v`.
- **Adopt (`v2.1.0`):** Supports `SOURCE_DIR` (`dev adopt`), detects `Cargo.toml`, and reads package/edition hints via `inspect` (`clean-target` respects `SOURCE_DIR`).

---

<div dir="rtl" align="right">

# فارسی

قالب ماژولار Rust تست‌شده زنده End-to-End روی **`rust:1.100.1-bookworm`** همراه کش مشترک `cargo` (`1000:1000`)، پوشه `src/target/` مجزا و هوک `clean-target` برای آزادسازی چند گیگابایت فضای SSD پیش از بایگانی.

## ساخت پروژه جدید (`v2.0.0`)

- پیش‌فرض (`mariadb` مشترک): `dev create rust my-rust-api`
- PostgreSQL مشترک یا `local-db`: `--db postgres` یا `--db postgres --db-version 17.12-alpine`
- بدون دیتابیس یا خالی: `--db none` / `--mode empty`

## هوک‌ها و صرفه‌جویی در SSD

- هوک‌ها: `check`، `build`، `test`، `clean-target` و `shell`.
- `CARGO_HOME=/cargo-cache` روی Volume مشترک `dockerlab_cargo_cache` (`1000:1000`) و `CARGO_TARGET_DIR=/app/target` مجزا داخل `./src/target/` قرار دارد.
- پیش از بایگانی حتماً `dev run my-rust-api clean-target` و سپس `dev archive my-rust-api --dump-db` بزنید.

## وابستگی‌های بومی، Hot-reload و پروفایل `worker`

- در صورت نیاز به کتابخانه‌های اضافه مثل `pkg-config` یا `libssl-dev`، فقط یک ایمیج مشترک `dockerlab/rust:stable` بسازید (نه ایمیج اختصاصی برای هر پروژه).
- برای Hot-reload مقدار `APP_CMD=cargo watch -x run` را در `.env` ریشه تنظیم کنید.
- هرگز `docker compose down -v` اجرا نکنید.
- **اتصال پروژه موجود (`v2.1.0`):** پشتیبانی از `SOURCE_DIR`، تشخیص `Cargo.toml` و پشتیبانی `clean-target` از `SOURCE_DIR`.

</div>
