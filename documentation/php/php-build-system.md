# سیستم Build، Hash و Deduplication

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
