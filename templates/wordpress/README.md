# DockerLab WordPress Template

[English](#english) | [فارسی](#فارسی)

---

# English

Modular WordPress stack template using shared `dockerlab/php:{8.3,8.4,8.5}` images and **official pinned `nginx:*-alpine` / `httpd:*-alpine` images with read-only config mounts** (no per-project image builds).

## Create a New Project (`v2.0.0`)
```bash
dev create wordpress my-site --web nginx --web-tag 1.30.9-alpine --runtime-version 8.4 --mode fresh
# Install a specific WordPress version:
dev create wordpress my-site --app-version 6.7.2 --mode fresh
# Use an isolated per-project MariaDB version (local-db):
dev create wordpress my-legacy --db mariadb --db-version 10.11.20 --mode fresh
```

## Day-to-Day Operations
```bash
dev web switch my-site apache
dev upgrade my-site web --tag 1.31.11-alpine
dev upgrade my-site php --version 8.5
dev service add redis my-site
dev snapshot create my-site --label before-plugin-update
dev run my-site cron
```

## Key Architecture Notes
- **`wp-config.php` outside web root:** `config/wp-config.docker.php` mounts to `/var/www/wp-config.php:ro`.
- **Network isolation:** Only `php` joins `dockerlab-services`. `nginx`/`apache` (and optional `local-db`) attach only to `dlab-edge-<project>`.
- **Host permissions:** `php` runs as `HOST_UID:HOST_GID` (`1000:1000`) with `FS_METHOD='direct'`.
- **Tested with WooCommerce, Redis & Imagick:** Imagick supports JPEG/PNG/WebP; `redis-cache` isolates keys via `WP_REDIS_PREFIX`. Save **Settings -> Permalinks -> Save Changes** once after activating WooCommerce.
- **OPcache:** Template sets `opcache.revalidate_freq = 0` in `config/php-override.ini` for instant dev reloads.
- **Safety:** NEVER run `docker compose down -v`.
- **Adopt (`v2.1.0`):** Supports `SOURCE_DIR` (in-place or `--copy`/`--move`), auto-detects `$wp_version` from `wp-includes/version.php` via `inspect` (zero secrets printed).

---

<div dir="rtl" align="right">

# فارسی

قالب ماژولار WordPress در DockerLab که از ایمیج‌های مشترک `dockerlab/php:{8.3,8.4,8.5}` و **ایمیج‌های رسمی پین‌شده `nginx:*-alpine` و `httpd:*-alpine` با mount فقط-خواندنی کانفیگ** استفاده می‌کند (بدون ساخت Image به‌ازای هر پروژه).

## ساخت پروژه جدید (`v2.0.0`)

- ساخت عادی: `dev create wordpress my-site --web nginx --web-tag 1.30.9-alpine --runtime-version 8.4 --mode fresh`
- نسخه مشخص WordPress: `dev create wordpress my-site --app-version 6.7.2 --mode fresh`
- دیتابیس ایزوله `local-db` (مثلاً MariaDB 10.11): `dev create wordpress my-legacy --db mariadb --db-version 10.11.20 --mode fresh`

## عملیات رایج

- سوییچ وب‌سرور بدون ری‌استارت PHP: `dev web switch my-site apache`
- ارتقای امن وب‌سرور: `dev upgrade my-site web --tag 1.31.11-alpine`
- ارتقای کنترل‌شده PHP (با گارد `composer.json` و Rollback): `dev upgrade my-site php --version 8.5`
- فعال‌سازی Redis وسط پروژه: `dev service add redis my-site`
- Snapshot آنلاین دیتابیس: `dev snapshot create my-site --label before-plugin-update`
- اجرای WP-Cron محلی: `dev run my-site cron`

## نکات کلیدی

- **`wp-config.php` خارج از Web Root:** فایل `config/wp-config.docker.php` روی `/var/www/wp-config.php:ro` مانت می‌شود.
- **ایزولاسیون شبکه:** فقط `php` به `dockerlab-services` متصل است؛ وب‌سرور و `local-db` فقط روی `dlab-edge-<project>` قرار می‌گیرند.
- **مالکیت فایل‌ها:** `php` با `HOST_UID:HOST_GID` (`1000:1000`) و `FS_METHOD='direct'` اجرا می‌شود.
- **WooCommerce، Redis و Imagick:** پشتیبانی JPEG/PNG/WebP فعال است؛ پس از فعال‌سازی WooCommerce یک‌بار **Settings → Permalinks → Save Changes** را ذخیره کنید.
- **OPcache توسعه:** `opcache.revalidate_freq = 0` در `config/php-override.ini` فعال است.
- **ایمنی:** هرگز `docker compose down -v` اجرا نکنید.
- **اتصال پروژه موجود (`v2.1.0`):** پشتیبانی از `SOURCE_DIR` (درجا یا `--copy`/`--move`) و تشخیص خودکار `$wp_version` از `wp-includes/version.php` در `dev adopt`.

</div>
