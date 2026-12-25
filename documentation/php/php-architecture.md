# معماری PHP Feature Profile System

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
