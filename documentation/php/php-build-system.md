# PHP Build, Hash & Deduplication System

[English](#english) | [فارسی](#فارسی)

---

# English

All hash calculation and validation logic lives in `infrastructure/php/scripts/common.sh` (function `resolve_spec_json`).

## Base Manifest Hash

SHA-256 computed over:
- `schema_version`, `php_version`, version metadata, and Composer configuration from `manifests/versions.json`
- Full contents of `manifests/core.json`
- SHA-256 hashes of `Dockerfile`, `config/php.ini`, `config/development.ini`, and `config/production.ini`

## Profile Hash

SHA-256 computed over:
- `schema_version` and `manifest_version`
- `php_version` and `base_manifest_hash`
- Sorted, deduplicated array of extensions (after expanding `depends_on` and removing core extensions)
- For each extension: its JSON definition in `manifests/extensions.json` plus the SHA-256 of `extensions/<installer>`
- SHA-256 hashes of `extensions/install.sh`, `extensions/_helpers.sh`, and `Dockerfile.profile`

The first 12 hex characters form the immutable canonical tag:

```text
dockerlab/php:<php_version>-p-<hash12>
```

## Detecting `STALE` Images & Rebuilding

The mere presence of a tag like `dockerlab/php:8.5-redis` does not guarantee validity. Scripts compare the `org.dockerlab.base.hash` and `org.dockerlab.profile.hash` labels against the currently computed hashes:
- **MATCH (`VALID`)**: Reused immediately without rebuilding.
- **MISMATCH (`STALE`)**: Prints a warning, builds a new image with the updated hash, and moves the alias tag to the fresh image.

To force a rebuild:

```bash
./scripts/build-profile.sh 8.5 redis --force
./scripts/build-profile.sh 8.5 redis --no-cache
```

---

<div dir="rtl" align="right">

# فارسی

تمام منطق محاسبه Hash و اعتبارسنجی در `infrastructure/php/scripts/common.sh` (تابع `resolve_spec_json`) قرار دارد.

## Base Manifest Hash

SHA-256 از:
- `schema_version`، `php_version`، اطلاعات نسخه و Composer در `manifests/versions.json`
- محتوای `manifests/core.json`
- SHA-256 فایل‌های `Dockerfile`، `config/php.ini`، `config/development.ini`، `config/production.ini`

## Profile Hash

SHA-256 از:
- `schema_version` و `manifest_version`
- `php_version` و `base_manifest_hash`
- آرایه مرتب و بدون تکرار Extensionها (پس از Expand کردن `depends_on` و حذف Coreها)
- برای هر Extension: تعریف JSON آن در `manifests/extensions.json` + SHA-256 اسکریپت `extensions/<installer>`
- SHA-256 فایل‌های `extensions/install.sh`، `extensions/_helpers.sh` و `Dockerfile.profile`

۱۲ کاراکتر اول به‌عنوان Tag تغییرناپذیر استفاده می‌شود:

```text
dockerlab/php:<php_version>-p-<hash12>
```

## تشخیص Image قدیمی (`STALE`) و Rebuild

صرفاً وجود Tag مثل `dockerlab/php:8.5-redis` به معنی معتبر بودن آن نیست. اسکریپت‌ها Labelهای `org.dockerlab.base.hash` و `org.dockerlab.profile.hash` را با Hash فعلی مقایسه می‌کنند:
- **MATCH (`VALID`)**: استفاده مجدد فوری بدون Build.
- **MISMATCH (`STALE`)**: چاپ هشدار، Build نسخه جدید با Hash جدید، و جابه‌جایی Alias Tag به Image تازه.

برای Rebuild اجباری:

```bash
./scripts/build-profile.sh 8.5 redis --force
./scripts/build-profile.sh 8.5 redis --no-cache
```

</div>
