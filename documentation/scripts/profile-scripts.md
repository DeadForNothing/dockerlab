# Profile, Resolve & Inspect Scripts

[English](#english) | [فارسی](#فارسی)

---

# English

## `build-profile.sh`
- **Purpose:** Dynamically build or reuse deduplicated, order-independent profile images.
- **Syntax:**
  - `./scripts/build-profile.sh [OPTIONS] <php_version> [ext1 ext2 ...]`
  - `./scripts/build-profile.sh [OPTIONS] <php_version> <profile_name>` (e.g. `8.3 full`)
  - `./scripts/build-profile.sh [OPTIONS] --php <ver> --profile <name> [ext1 ...]`
  - `./scripts/build-profile.sh [OPTIONS] --config <project.yaml>`
- **Options:** `--force`, `--force-base`, `--no-cache`, `--print-image`.
- **Behavior:** Builds the base image first if missing or `STALE`. Duplicate extensions are removed and sorted. Profiles with zero optional extensions resolve directly to `base`. For `include_all_supported` profiles (such as `full`), incompatible extensions are explicitly reported with a warning.

## `resolve-profile.sh`
- **Purpose:** Read-only — computes hash, canonical tag, alias tags, and cache status without building.
- **Options:** `--json`, `--image-only`, `--canonical-only`, `--php`, `--profile`, `--config`.
- **Example:** `./scripts/resolve-profile.sh --config examples/project-config.example.yaml`

## `list-profiles.sh` & `list-extensions.sh`
- **Purpose:** Read-only — lists all profiles (with local cache status per PHP version) and all Core/Optional/Development extensions.

## `inspect-image.sh`
- **Purpose:** Read-only — displays Docker image details, labels, hash comparison (`MATCH`/`MISMATCH`), and runs `php -v`, `composer --version`, `php -m`, `php --ri <ext>`, and `php-fpm -tt`.
- **Syntax:** `./scripts/inspect-image.sh 8.5 redis imagick` or `./scripts/inspect-image.sh --image dockerlab/php:8.4-base`

---

<div dir="rtl" align="right">

# فارسی

## `build-profile.sh`
- **کاربرد:** ساخت پویا یا استفاده مجدد از Profile Image بدون تکرار (Order-independent).
- **Syntax:**
  - `./scripts/build-profile.sh [OPTIONS] <php_version> [ext1 ext2 ...]`
  - `./scripts/build-profile.sh [OPTIONS] <php_version> <profile_name>` (مثال: `8.3 full`)
  - `./scripts/build-profile.sh [OPTIONS] --php <ver> --profile <name> [ext1 ...]`
  - `./scripts/build-profile.sh [OPTIONS] --config <project.yaml>`
- **گزینه‌ها:** `--force`، `--force-base`، `--no-cache`، `--print-image`.
- **رفتار:** اگر Base Image نبود یا `STALE` بود، ابتدا آن را می‌سازد. Extensionهای تکراری حذف و مرتب می‌شوند. برای Profile بدون Extension اختیاری، مستقیماً `base` برگردانده می‌شود. در Profileهای `include_all_supported` (مثل `full`)، Extensionهای ناسازگار با هشدار صریح گزارش می‌شوند.

## `resolve-profile.sh`
- **کاربرد:** Read-only — محاسبه Hash، Canonical Tag، Alias Tagها و وضعیت کش بدون Build.
- **گزینه‌ها:** `--json`، `--image-only`، `--canonical-only`، `--php`، `--profile`، `--config`.
- **مثال:** `./scripts/resolve-profile.sh --config examples/project-config.example.yaml`

## `list-profiles.sh` و `list-extensions.sh`
- **کاربرد:** Read-only — نمایش فهرست Profileها (و وضعیت محلی آن‌ها برای هر نسخه PHP) و تمام Extensionهای Core/Optional/Development.

## `inspect-image.sh`
- **کاربرد:** Read-only — نمایش جزییات Docker Image، Labelها، مقایسه Hash (`MATCH`/`MISMATCH`) و اجرای `php -v`، `composer --version`، `php -m`، `php --ri <ext>` و `php-fpm -tt`.
- **Syntax:** `./scripts/inspect-image.sh 8.5 redis imagick` یا `./scripts/inspect-image.sh --image dockerlab/php:8.4-base`

</div>
