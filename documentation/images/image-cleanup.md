# Safe Image Cleanup

[English](#english) | [فارسی](#فارسی)

---

# English

Before performing any cleanup, follow [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md).

## `v2.0.0` `dev clean` CLI (Recommended)

In DockerLab `v2.0.0`, use `dev clean` (alias for `dev cleanup`) for safe, label-aware cleanup that **protects `archived` projects** via image reference counting and a fail-safe guard:

```bash
# Dry-run preview (default — deletes nothing)
dev clean --dry-run

# Execute targeted cleanup explicitly
dev clean --execute [--containers] [--networks] [--dangling-images] [--unused-images]
```

## PHP Infrastructure Cleanup Script (`clean.sh`)

```bash
cd ~/DockerLab/infrastructure/php

# 1. Full dry-run report (default — deletes nothing)
./scripts/clean.sh

# 2. Show only stale images
./scripts/clean.sh --stale

# 3. Interactively remove only stale images with no attached containers
./scripts/clean.sh --stale --execute

# 4. Interactively remove all managed, unused PHP images
./scripts/clean.sh --images --execute
```

- Images outside DockerLab are **never** removed by `clean.sh`.
- **Full cleanup record (with explicit user confirmation):** All obsolete, unreferenced images (`wordpress:php8.3-apache`, `wordpress:php8.3-fpm`, `wordpress:php8.4-apache`, `wordpress:php8.4-fpm`, `dockerlab/php:8.3`, `dockerlab/php:8.4`, `dockerlab/php:8.5`, `phpmyadmin:latest`, `mariadb:11.8`, and `nginx:stable-alpine`) were removed. Only `19` DockerLab-managed images (`18` PHP + `1` Nginx, totaling `3.068 GB`) remain.
- Volumes and databases are **always** excluded from `clean.sh`.

---

<div dir="rtl" align="right">

# فارسی

قبل از هرگونه پاک‌سازی، [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) را رعایت کنید.

## دستور `dev clean` در `v2.0.0` (روش پیشنهادی)

در نسخه `v2.0.0` ابزار `dev clean` (نام مستعار `dev cleanup`) برای پاک‌سازی امن با **محافظت از پروژه‌های `archived`** (از طریق شمارش ارجاع ایمیج‌ها و گارد `fail-safe`) در دسترس است:

```bash
# پیش‌نمایش بدون حذف (پیش‌فرض)
dev clean --dry-run

# اجرای صریح پاک‌سازی هدفمند
dev clean --execute [--containers] [--networks] [--dangling-images] [--unused-images]
```

## اسکریپت پاک‌سازی زیرساخت PHP (`clean.sh`)

```bash
cd ~/DockerLab/infrastructure/php

# 1. گزارش کامل Dry Run (پیش‌فرض — هیچ چیزی حذف نمی‌شود)
./scripts/clean.sh

# 2. نمایش فقط Imageهای منقضی (STALE)
./scripts/clean.sh --stale

# 3. حذف تعاملی فقط Imageهای STALE بدون Container متصل
./scripts/clean.sh --stale --execute

# 4. حذف تعاملی تمام Imageهای PHP مدیریت‌شده و بدون استفاده
./scripts/clean.sh --images --execute
```

- Imageهای خارج از DockerLab **هرگز** توسط `clean.sh` حذف نمی‌شوند.
- **گزارش پاک‌سازی کامل (با تأیید صریح کاربر):** تمام Imageهای منسوخ و بدون وابستگی (`wordpress:php8.3-apache`، `wordpress:php8.3-fpm`، `wordpress:php8.4-apache`، `wordpress:php8.4-fpm`، `dockerlab/php:8.3`، `dockerlab/php:8.4`، `dockerlab/php:8.5`، `phpmyadmin:latest`، `mariadb:11.8` و `nginx:stable-alpine`) حذف شدند. فقط `19` Image مدیریت‌شده DockerLab (`18` PHP + `1` Nginx، مجموع `3.068 GB`) باقی مانده است.
- Volumeها و دیتابیس‌ها **همیشه** از عملیات `clean.sh` مستثنا هستند.

</div>
