# قالب ماژولار Rust در DockerLab (`templates/rust/`)

> **وضعیت:** **تست‌شده زنده End-to-End** روی `rust:1.100.1-bookworm` (همراه `--db mariadb`، کش مشترک `cargo` با مالکیت `1000:1000`، `clean-target` و JSON فارسی).

این قالب از ایمیج رسمی و پین‌شده `rust:1.100.1-bookworm` استفاده می‌کند و برای جلوگیری از پرشدن SSD و دانلود تکراری crateها طراحی شده است.

## ساخت پروژه جدید

```bash
dev create rust my-rust-api               # پیش‌فرض mariadb — اسکلت مینیمال بدون crate سنگین
dev create rust my-rust-api --db postgres # ساخت خودکار DB/Role در PostgreSQL 18 + DATABASE_URL
dev create rust my-rust-api --db none     # بدون دیتابیس
dev create rust my-rust-api --mode empty  # خالی برای کلون کردن ریپوی GitHub در src/
```

## Hookهای کاربردی

```bash
dev run my-rust-api check         # cargo check
dev run my-rust-api build         # cargo build
dev run my-rust-api test          # cargo test
dev run my-rust-api clean-target  # پاک‌سازی امن فقط src/target/ برای بایگانی سبک
dev run my-rust-api shell         # ورود به شل کانتینر app
```

## صرفه‌جویی چندگیگابایتی در SSD هنگام بایگانی

در این قالب عمداً:
- **`CARGO_HOME=/cargo-cache`** روی Volume مشترک `dockerlab_cargo_cache` قرار می‌گیرد (مالکیت `1000:1000` توسط `adapter.sh` تنظیم می‌شود).
- **`CARGO_TARGET_DIR=/app/target`** جدا برای هر پروژه داخل `./src/target/` می‌ماند و در `.gitignore` نادیده گرفته شده است.

پیش از بایگانی پروژه، حتماً دستور زیر را بزنید تا چند گیگابایت فضای دیسک آزاد شود:

```bash
dev run my-rust-api clean-target
dev archive my-rust-api --dump-db
```

اگر Volume کش مشترک را دستی ساختید، یک‌بار مالکیت آن را اصلاح کنید:

```bash
docker run --rm --user 0:0 \
  -v dockerlab_cargo_cache:/cargo-cache \
  rust:1.100.1-bookworm chown -R 1000:1000 /cargo-cache
```

## وابستگی‌های C / SSL (`build-essential` و `pkg-config`)

ایمیج رسمی `rust:1.100.1-bookworm` بر پایه `buildpack-deps` ساخته می‌شود و معمولاً `build-essential` / `gcc` را در خود دارد. اگر در آینده یک crate نیاز به کتابخانه‌هایی مثل `pkg-config` یا `libssl-dev` داشت، به‌جای ساخت ایمیج به ازای هر پروژه، می‌توان فقط **یک ایمیج مشترک `dockerlab/rust:stable`** ساخت و همه پروژه‌های Rust را به آن متصل کرد.

## Hot-reload با `cargo-watch` یا `bacon`

در صورت نیاز به reload خودکار هنگام توسعه، `cargo-watch` یا `bacon` را یک‌بار در Volume کش مشترک نصب کنید و در `.env` ریشه تنظیم نمایید:

```env
APP_CMD=cargo watch -x run
```

## استفاده با PostgreSQL

کافی است هنگام ساخت پروژه فلگ `--db postgres` را بدهید تا CLI به‌صورت خودکار سرویس `dockerlab-postgres` را (بدون دست‌زدن به سرویس‌های دیگر) بالا بیاورد، دیتابیس و Role مجزا بسازد، `DATABASE_URL=postgresql://...` را در `src/.env` بنویسد و در `dev archive --dump-db` / `dev restore --restore-db` از `pg_dump`/`psql` استفاده کند:

```bash
dev create rust my-rust-api --db postgres
```

## پروفایل اختیاری `worker`

برای فعال‌سازی کانتینر `worker` با همان ایمیج `rust:1.100.1-bookworm`، `WORKER_CMD` را در `.env` مشخص و در `dockerlab.yml` مقدار `profiles: [worker]` را اضافه کنید، سپس `dev sync` و `dev restart` بزنید.
