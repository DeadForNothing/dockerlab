# پاک‌سازی امن Imageها

قبل از هرگونه پاک‌سازی، [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) را رعایت کنید.

```bash
cd /home/alireza/DockerLab/infrastructure/php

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
