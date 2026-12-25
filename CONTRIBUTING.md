# Contributing to DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

Thank you for contributing to DockerLab! Please follow these guidelines to keep the infrastructure safe, minimal, and stack-agnostic.

## Core Design Principles

1. **No stack-specific conditionals in `cli/core/`** — keep stack logic inside `templates/<stack>/adapter.json` and `templates/<stack>/adapter.sh`.
2. **Never commit secrets or personal paths** — do not commit `.env` files, SQL dumps, tokens, private keys, or machine-specific home paths (use `~/` or `DOCKERLAB_ROOT`).
3. **Never add destructive defaults** — no `docker compose down -v`, `docker volume prune`, `docker system prune -a`, or `docker builder prune`.
4. **Keep `templates/*/guide.md` pure English (no HTML tags)** — `dev guide <stack>` prints them directly in the terminal. Bilingual documentation belongs in `README.md` and `documentation/`.

## Checklist for Adding a New Stack Adapter

Create `templates/<stack>/` with:
- [ ] `adapter.json` (runtime, `detect` rules, `allowed_webservers`, `default_database` / `allowed_databases`, `ports`, optional `shared_cache_volumes`, `secrets`, `modes`, `healthcheck`, `hooks`)
- [ ] `compose.yml` (uses `${SOURCE_DIR:-./src}`, ports bound strictly to `127.0.0.1`, `edge` network, optional `dockerlab-services`)
- [ ] `dockerlab.yml` and `.env.example` (no real secrets)
- [ ] `.gitignore` (ignores `.env`, `*.sql`, `*.sql.gz`, logs, build artifacts)
- [ ] `adapter.sh` (`chmod +x`, resolves `SOURCE_DIR`, optional read-only JSON `inspect` hook with zero secrets)
- [ ] `guide.md` (short pure-English terminal guide, zero HTML)
- [ ] `README.md` (bilingual EN/FA with `[English](#english) | [فارسی](#فارسی)`)

## Local Checks Before Opening a Pull Request

```bash
# Python & shell syntax checks
python3 -m py_compile cli/dev cli/core/*.py
for s in templates/*/adapter.sh infrastructure/database/scripts/*.sh; do bash -n "$s"; done

# Validate Compose files and CLI metadata
dev --version
dev --help
dev completion bash | bash -n
dev guide stacks
dev guide upgrades
```

Make sure all Markdown links resolve with zero broken references and that no real secrets appear in `git diff`.

---

<div dir="rtl" align="right">

# فارسی

از مشارکت شما در توسعه DockerLab سپاسگزاریم! برای حفظ سادگی، ایمنی و استقلال معماری، لطفاً این اصول را رعایت کنید.

## اصول کلیدی طراحی

1. **عدم نوشتن شرط استک‌محور در `cli/core/`** — تمام منطق اختصاصی هر استک باید داخل `templates/<stack>/adapter.json` و `templates/<stack>/adapter.sh` قرار گیرد.
2. **ممنوعیت Commit کردن Secret یا مسیر شخصی** — هرگز فایل `.env` واقعی، Dump دیتابیس، توکن، کلید خصوصی یا مسیر کاربر مشخص را Commit نکنید (از `~/` یا `DOCKERLAB_ROOT` استفاده نمایید).
3. **عدم افزودن رفتار مخرب پیش‌فرض** — دستورات `docker compose down -v`، `docker volume prune`، `docker system prune -a` و `docker builder prune` مجاز نیستند.
4. **نگه‌داشتن `templates/*/guide.md` فقط به انگلیسی و بدون تگ HTML** — چون دستور `dev guide <stack>` آن‌ها را مستقیم در ترمینال چاپ می‌کند. مستندات دوزبانه در `README.md` و `documentation/` قرار می‌گیرند.

## چک‌لیست افزودن یک آداپتر (استک) جدید

یک پوشه `templates/<stack>/` بسازید شامل:
- [ ] `adapter.json` (مشخصات runtime، قوانین `detect`، وب‌سرورها، دیتابیس‌های مجاز، پورت‌ها، کش مشترک اختیاری، secretها، `modes`، `healthcheck` و `hooks`)
- [ ] `compose.yml` (استفاده از `${SOURCE_DIR:-./src}`، اتصال پورت‌ها فقط به `127.0.0.1`، شبکه `edge` و `dockerlab-services` در صورت نیاز)
- [ ] `dockerlab.yml` و `.env.example` (بدون رمز واقعی)
- [ ] `.gitignore` (نادیده‌گرفتن `.env`، `*.sql`، `*.sql.gz`، لاگ‌ها و خروجی‌های Build)
- [ ] `adapter.sh` (`chmod +x`، پشتیبانی از `SOURCE_DIR` و هوک اختیاری فقط-خواندنی `inspect` بدون چاپ Secret)
- [ ] `guide.md` (راهنمای کوتاه فقط انگلیسی برای ترمینال، بدون HTML)
- [ ] `README.md` (دوزبانه EN/FA)

## بررسی‌های محلی پیش از ارسال Pull Request

- اجرای `python3 -m py_compile cli/dev cli/core/*.py` و `bash -n` روی اسکریپت‌های شل.
- اجرای `dev --version`، `dev --help`، `dev completion bash | bash -n`، `dev guide stacks` و `dev guide upgrades`.
- اطمینان از نبود لینک شکسته در فایل‌های Markdown و نبود هیچ Secret واقعی در `git diff`.

</div>
