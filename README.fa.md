<div dir="rtl" align="right">

# DockerLab (`v2.2.0`)

[English](./README.md#english) | **فارسی**

این فایل برای حفظ سازگاری لینک‌های قبلی نگهداری می‌شود. مستند اصلی و کامل **دوزبانه (انگلیسی + فارسی)** در [README.md](./README.md) قرار دارد.

## خلاصه سریع `v2.2.0`

- **اتصال پروژه‌های موجود (`dev adopt`):** اتصال پروژه‌های محلی درجا با `SOURCE_DIR` (بدون آلوده‌کردن `.git`)، `--copy`/`--move` یا کلون Git، همراه تشخیص هوشمند استک، بررسی `composer.json`، `--spec` امن و `--import-db` (`dev guide adopt`).
- **۶ استک تست‌شده End-to-End:** `wordpress`، `laravel`، `python`، `node`، `go` و `rust`.
- **تگ‌های رسمی Read-only وب‌سرور:** `dev images tags`، `--web-tag`، `dev web switch` و `dev upgrade <project> web --tag`.
- **پروفایل `local-db` ایزوله:** `--db-version <tag>` با تشخیص خودکار مسیر Volume در PostgreSQL (`<=17` و `>=18`).
- **ارتقای کنترل‌شده PHP:** `dev upgrade <project> php --version <8.x>` همراه گارد `composer.json` و Rollback خودکار.
- **Snapshot آنلاین و Redis اختیاری:** `dev snapshot {create,list,restore,delete}` و `dev service {list,add,remove} redis`.
- **شمارش ارجاع ایمیج در پاک‌سازی امن:** `dev clean --dry-run` (حفاظت از پروژه‌های `archived` و حالت `fail-safe`) و `--execute --unused-images`.

## لینک‌های کلیدی

- [README اصلی (EN/FA)](./README.md)
- [فهرست کامل مستندات](./documentation/README.md)
- [راهنمای `dev` CLI](./documentation/cli/README.md)
- [راهنمای آپگرید دیتابیس مشترک](./documentation/operations/database-upgrade-guide.md)
- [مشارکت](./CONTRIBUTING.md) · [سیاست امنیتی](./SECURITY.md) · [تغییرات (`CHANGELOG.md`)](./CHANGELOG.md) · [قوانین ایمنی](./DOCKER_SAFETY.md)

</div>
