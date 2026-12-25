# اسکریپت‌های Build

## `build-base.sh`
- **کاربرد:** ساخت یا استفاده مجدد از `dockerlab/php:<ver>-base`.
- **Syntax:** `./scripts/build-base.sh [--force] [--no-cache] [--print-image] <php_version>`
- **پیش‌نیاز:** Docker فعال، `python3`، اینترنت برای دانلود بسته‌های Debian/Composer در اولین Build.
- **خروجی:** نام Image، وضعیت (`reused` / `built`) و ۱۲ کاراکتر Hash.
- **مثال:** `./scripts/build-base.sh 8.5`
- **رفتار در خطا:** نسخه نامعتبر، قطع Docker یا خطای Build باعث توقف با کد غیرصفر می‌شود.
- **خطر احتمالی:** `--force` / `--no-cache` باعث بازسازی Base Image و `STALE` شدن Profileهای وابسته می‌شود.

## `build-all.sh`
- **کاربرد:** اجرای `build-base.sh` روی تمام نسخه‌های `status: "supported"` در `manifests/versions.json`.
- **Syntax:** `./scripts/build-all.sh [--with-profiles] [--force] [--no-cache]`
- **مثال:** `./scripts/build-all.sh` یا `./scripts/build-all.sh --with-profiles`

## `build-all-profiles.sh`
- **کاربرد:** ساخت تمام Profileهای `profiles/*.json` برای تمام (یا نسخه‌های مشخص‌شده) PHP.
- **Syntax:** `./scripts/build-all-profiles.sh [--force] [--no-cache] [php_version ...]`
- **مثال:** `./scripts/build-all-profiles.sh 8.5`
