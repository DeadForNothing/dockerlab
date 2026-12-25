# PHP Extensions & Registry Management

[English](#english) | [فارسی](#فارسی)

---

# English

## Extension Categories

### Core (installed in all base images — `manifests/core.json`)
`pdo_mysql`, `mysqli`, `mbstring`, `exif`, `pcntl`, `bcmath`, `gd` (with FreeType + JPEG + WebP), `zip`, `intl`, `opcache`.

### Optional (`manifests/extensions.json`)
- **`redis` (`6.4.0`)**: PhpRedis client extension (independent from the Redis server service).
- **`imagick` (`3.8.1`)**: Image processing with 247 supported formats (including PNG, JPEG, WebP, AVIF, HEIC, PDF, SVG). Runtime libraries are preserved while `libmagickwand-dev` is purged after installation.
- **`soap` (`bundled`)**: Compiled from PHP's bundled source; `libxml2` is retained and `libxml2-dev` is purged if newly installed.

### Development (`manifests/extensions.json`)
- **`xdebug` (`3.5.3`)**: Installed as a `zend_extension`. The default configuration in `/usr/local/etc/php/conf.d/98-dockerlab-xdebug.ini` sets `xdebug.mode = off` and `xdebug.start_with_request = trigger` to avoid runtime overhead; enable it with `XDEBUG_MODE=debug,develop`.

## Inspecting the Live List from CLI

```bash
cd ~/DockerLab/infrastructure/php
./scripts/list-extensions.sh
```

## Adding a New Extension (Without Editing Dockerfiles)

1. Write a standalone installer script in `extensions/<name>.sh` using helpers from `_helpers.sh`, and run `chmod +x`.
2. Install runtime dependencies via `apt_install_runtime` and track/remove build headers via `apt_install_build_track` + `trap`.
3. Register the complete entry in `manifests/extensions.json` (`type`, `installer`, `version`, `system_dependencies`, `verification`, `supported_php_versions`, `status`, `depends_on`).
4. Verify with `./scripts/build-profile.sh 8.4 <name>` and `./scripts/inspect-image.sh 8.4 <name>`.
5. Because `profiles/full.json` sets `"include_all_supported": true`, the `full` profile automatically includes the new extension.

---

<div dir="rtl" align="right">

# فارسی

## دسته‌بندی Extensionها

### Core (نصب‌شده در تمام Base Imageها — `manifests/core.json`)
`pdo_mysql`، `mysqli`، `mbstring`، `exif`، `pcntl`، `bcmath`، `gd` (با FreeType + JPEG + WebP)، `zip`، `intl`، `opcache`.

### Optional (`manifests/extensions.json`)
- **`redis` (`6.4.0`)**: کلاینت PhpRedis (مستقل از سرویس Redis Server).
- **`imagick` (`3.8.1`)**: پردازش تصویر با 247 فرمت پشتیبانی‌شده (شامل PNG, JPEG, WebP, AVIF, HEIC, PDF, SVG). کتابخانه‌های Runtime حفظ و `libmagickwand-dev` پس از نصب حذف می‌شود.
- **`soap` (`bundled`)**: از سورس داخلی PHP کامپایل می‌شود؛ `libxml2` حفظ و `libxml2-dev` در صورت نصب جدید حذف می‌شود.

### Development (`manifests/extensions.json`)
- **`xdebug` (`3.5.3`)**: به‌صورت `zend_extension` نصب می‌شود. تنظیم پیش‌فرض `/usr/local/etc/php/conf.d/98-dockerlab-xdebug.ini` دارای `xdebug.mode = off` و `xdebug.start_with_request = trigger` است تا سرعت Runtime افت نکند؛ برای فعال‌سازی از `XDEBUG_MODE=debug,develop` استفاده کنید.

## مشاهده فهرست واقعی از CLI

```bash
cd ~/DockerLab/infrastructure/php
./scripts/list-extensions.sh
```

## افزودن Extension جدید (بدون دست‌کاری Dockerfile)

1. اسکریپت نصب مستقل را در `extensions/<name>.sh` با استفاده از توابع `_helpers.sh` بنویسید و `chmod +x` بدهید.
2. وابستگی‌های Runtime را با `apt_install_runtime` نصب و Headerهای Build را با `apt_install_build_track` + `trap` حذف کنید.
3. ورودی کامل آن را در `manifests/extensions.json` ثبت کنید (`type`, `installer`, `version`, `system_dependencies`, `verification`, `supported_php_versions`, `status`, `depends_on`).
4. تست کنید: `./scripts/build-profile.sh 8.4 <name>` و `./scripts/inspect-image.sh 8.4 <name>`.
5. به‌دلیل `"include_all_supported": true` در `profiles/full.json`، Profile `full` به‌طور خودکار Extension جدید را دریافت می‌کند!

</div>
