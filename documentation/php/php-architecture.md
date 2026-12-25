# PHP Feature Profile System Architecture

[English](#english) | [فارسی](#فارسی)

---

# English

The PHP subsystem in `infrastructure/php/` is organized into three layers:

1. **Base Images (`Dockerfile`)**: Built from `php:${PHP_VERSION}-fpm-bookworm` with the Composer binary copied from `composer:2.11`.
2. **Extension Registry (`manifests/extensions.json`)**: Central definition for optional and development extensions, including pinned versions, build/runtime dependencies, installer scripts, and live PHP verification checks.
3. **Profile Images (`Dockerfile.profile`)**: Layered directly on top of the matching PHP version's base image. After installing extensions, every build runs a regression check against all pre-existing modules and validates `php-fpm -tt`.

## File Layout

```text
infrastructure/php/
├── Dockerfile
├── Dockerfile.profile
├── .dockerignore
├── config/          # php.ini, development.ini, production.ini
├── extensions/      # _helpers.sh, install.sh, redis.sh, imagick.sh, soap.sh, xdebug.sh
├── manifests/       # versions.json, core.json, extensions.json
├── profiles/        # base.json, wordpress.json, redis.json, imagick.json, development.json, full.json
├── examples/        # project-config.example.yaml
└── scripts/         # common.sh and build/resolve/list/inspect/clean scripts
```

## Note on `$PHPIZE_DEPS`

Official `php:*-fpm-bookworm` images pre-install compiler tooling (`gcc`, `make`, `autoconf`, etc.). These tools are intentionally retained in the base image so profile images can compile PECL/source extensions without re-downloading the toolchain. Extension-specific header packages (`libfreetype6-dev`, `libmagickwand-dev`, `libxml2-dev`, etc.) are purged immediately after installation, while runtime shared libraries are protected with `apt-mark manual`.

For additional English documentation and initial verification results, see [php-feature-system.md](../php-feature-system.md).

---

<div dir="rtl" align="right">

# فارسی

سیستم PHP در مسیر `infrastructure/php/` شامل سه لایه اصلی است:

1. **Base Images (`Dockerfile`)**: از `php:${PHP_VERSION}-fpm-bookworm` و باینری Composer از `composer:2.11` ساخته می‌شوند.
2. **Extension Registry (`manifests/extensions.json`)**: مرجع مرکزی تعریف Extensionهای Optional و Development همراه با نسخه پین‌شده، وابستگی‌های Build/Runtime، Installer و تست واقعی PHP.
3. **Profile Images (`Dockerfile.profile`)**: از روی Base Image همان نسخه PHP ساخته می‌شوند و پس از نصب Extensionها، رگرسیون تمام ماژول‌های قبلی و `php-fpm -tt` را تست می‌کنند.

## ساختار فایل‌ها

```text
infrastructure/php/
├── Dockerfile
├── Dockerfile.profile
├── .dockerignore
├── config/          # php.ini, development.ini, production.ini
├── extensions/      # _helpers.sh, install.sh, redis.sh, imagick.sh, soap.sh, xdebug.sh
├── manifests/       # versions.json, core.json, extensions.json
├── profiles/        # base.json, wordpress.json, redis.json, imagick.json, development.json, full.json
├── examples/        # project-config.example.yaml
└── scripts/         # common.sh و اسکریپت‌های build/resolve/list/inspect/clean
```

## نکته مهم درباره `$PHPIZE_DEPS`

در Image رسمی `php:*-fpm-bookworm` ابزارهای کامپایل (`gcc`، `make`، `autoconf`، ...) از قبل نصب هستند. در Base Image عمداً این ابزارها حذف نمی‌شوند تا Profile Imageها بتوانند Extensionهای PECL/Source را بدون دانلود مجدد کامپایل کنند؛ اما Headerهای اختصاصی هر Extension (`libfreetype6-dev`، `libmagickwand-dev`، `libxml2-dev` و ...) بلافاصله پس از نصب Purge می‌شوند و کتابخانه‌های Runtime با `apt-mark manual` محافظت می‌شوند.

برای مستندات تکمیلی انگلیسی و نتایج تست اولیه، [php-feature-system.md](../php-feature-system.md) را ببینید.

</div>
