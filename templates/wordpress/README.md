# قالب ماژولار WordPress در DockerLab

این قالب از معماری نهایی DockerLab استفاده می‌کند: **بدون ساخت Image جدید**، صرفاً با ویرایش `.env` می‌توانید نسخه PHP (`8.3` / `8.4` / `8.5`) و وب‌سرور (`nginx` یا `apache`) را انتخاب کنید.

## راه‌اندازی پروژه جدید

1. کپی قالب به مسیر پروژه و ایجاد `.env`:
   ```bash
   cp -a ~/DockerLab/templates/wordpress ~/Projects/mysite
   cd ~/Projects/mysite
   cp .env.example .env
   ```
2. مطمئن شوید سرویس‌های مشترک بالا هستند:
   ```bash
   docker compose -f ~/DockerLab/infrastructure/compose.yml --env-file ~/DockerLab/infrastructure/.env up -d
   ```
3. ساخت دیتابیس و کاربر مجزا (بدون نیاز به قرار دادن رمز `root` در پروژه):
   ```bash
   ~/DockerLab/infrastructure/database/scripts/create-project-db.sh mysite_db mysite_user
   ```
4. مقداردهی متغیرهای `.env` (`PROJECT_NAME`، `COMPOSE_PROJECT_NAME`، `APP_PORT`، `DB_*`، `REDIS_PASSWORD` و `REDIS_PREFIX`).
5. قرار دادن سورس WordPress داخل `./src/`.
6. بالاآوردن پروژه:
   ```bash
   # با وب‌سرور پیش‌فرض تعریف‌شده در COMPOSE_PROFILES (مثلاً nginx)
   docker compose up -d

   # یا سوییچ به Apache (بدون Rebuild)
   docker compose --profile nginx down
   COMPOSE_PROFILES=apache docker compose up -d
   ```

## سوییچ نسخه PHP (بدون Rebuild)
مقدار `PHP_VERSION` را در `.env` بین `8.3`، `8.4` و `8.5` تغییر دهید و اجرا کنید:
```bash
docker compose up -d php
```

## نکات کلیدی
- **`wp-config.php`:** فایل `config/wp-config.docker.php` روی `/var/www/wp-config.php` (خارج از Web Root) مانت می‌شود و WordPress آن را به‌صورت بومی می‌خواند.
- **ایزولاسیون شبکه:** فقط کانتینر `php` به شبکه مشترک `dockerlab-services` متصل است؛ وب‌سرور (`nginx`/`apache`) صرفاً روی شبکه اختصاصی `dl-edge-<project>` قرار دارد.
- **دسترسی فایل‌ها:** کانتینر `php` با `HOST_UID:HOST_GID` اجرا می‌شود و `FS_METHOD='direct'` فعال است تا آپلودها و پلاگین‌ها با مالکیت کاربر شما نوشته شوند.
- **توقف امن:** **هرگز از `docker compose down -v` استفاده نکنید.** برای توقف پروژه فقط از:
  ```bash
  docker compose down
  ```

## نکات تست‌شده با WooCommerce، Redis و Imagick
- **Imagick و WebP:** در هر دو `dockerlab/php:8.5` و `8.4`، ویرایشگر `WP_Image_Editor_Imagick` برای **JPEG، PNG و WebP** فعال است و تمام Thumbnailها با مالکیت `1000:1000` ساخته می‌شوند.
- **Redis Object Cache:** افزونه `redis-cache` همراه Drop-in (`wp-content/object-cache.php`) بدون نیاز به FTP و با ایزولاسیون کامل از طریق `WP_REDIS_PREFIX` کار می‌کند.
- **Loopback / WP-Cron:** روی آدرس `http://127.0.0.1:<port>`، درخواست Loopback از داخل کانتینر `php` به دلیل جداسازی شبکه کانتینری خطای `cURL error 7` می‌دهد. برای اجرای Cron در توسعه محلی می‌توانید از `docker compose exec php php /var/www/html/wp-cron.php` استفاده کنید (یا در آینده از نام دامنه محلی روی پورت `80` به‌عنوان `network alias` وب‌سرور بهره ببرید).
- **مستندسازی نکته `rewrite_rules`:** پس از فعال‌سازی WooCommerce یا تغییر نامک‌های فارسی، یک بار صفحه **Settings → Permalinks → Save Changes** را در پیشخوان ذخیره کنید تا مسیرهای `/product/...` و `/product-category/...` ثبت شوند.
