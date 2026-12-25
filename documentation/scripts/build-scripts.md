# Build Scripts

[English](#english) | [فارسی](#فارسی)

---

# English

## `build-base.sh`
- **Purpose:** Build or reuse `dockerlab/php:<ver>-base`.
- **Syntax:** `./scripts/build-base.sh [--force] [--no-cache] [--print-image] <php_version>`
- **Prerequisites:** Running Docker engine, `python3`, and internet access to fetch Debian/Composer packages on first build.
- **Output:** Image tag, status (`reused` / `built`), and 12-character hash.
- **Example:** `./scripts/build-base.sh 8.5`
- **Error behavior:** Invalid PHP version, unavailable Docker, or build failures exit with a non-zero status code.
- **Risk note:** `--force` / `--no-cache` rebuilds the base image and marks dependent profile images as `STALE`.

## `build-all.sh`
- **Purpose:** Runs `build-base.sh` for all versions marked `status: "supported"` in `manifests/versions.json`.
- **Syntax:** `./scripts/build-all.sh [--with-profiles] [--force] [--no-cache]`
- **Example:** `./scripts/build-all.sh` or `./scripts/build-all.sh --with-profiles`

## `build-all-profiles.sh`
- **Purpose:** Builds all profiles in `profiles/*.json` for all (or specified) PHP versions.
- **Syntax:** `./scripts/build-all-profiles.sh [--force] [--no-cache] [php_version ...]`
- **Example:** `./scripts/build-all-profiles.sh 8.5`

---

<div dir="rtl" align="right">

# فارسی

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

</div>
