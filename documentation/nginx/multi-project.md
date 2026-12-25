# Multi-Project Hosting with Nginx

[English](#english) | [فارسی](#فارسی)

---

# English

A single `dockerlab-nginx` container can serve multiple projects running different PHP versions concurrently:

| Project | Host | Path Inside Container | PHP-FPM Service | Image |
| --- | --- | --- | --- | --- |
| Project A | `site-a.local` | `/var/www/site-a` | `site-a-fpm:9000` | `dockerlab/php:8.3-wordpress` |
| Project B | `site-b.local` | `/var/www/site-b` | `site-b-fpm:9000` | `dockerlab/php:8.5-development` |
| Static Docs | `docs.local` | `/var/www/docs` | No PHP | — |

## Attaching & Detaching a Project

- **Attach:** Add `sites/<project>.conf`, mount the project directory at the identical path, connect PHP-FPM to the shared network (or dedicated Nginx edge network), and run `nginx -t && nginx -s reload`.
- **Detach:** Remove or rename `sites/<project>.conf` and run `nginx -s reload`. Other projects stay online without interruption.
- **Per-site logs:** Each virtual host writes to `/var/log/nginx/${SITE_SLUG}.access.log` and `${SITE_SLUG}.error.log`.

---

<div dir="rtl" align="right">

# فارسی

با یک کانتینر واحد `dockerlab-nginx` می‌توانید چندین پروژه با نسخه‌های مختلف PHP را هم‌زمان سرویس بدهید:

| پروژه | Host | مسیر داخل Container | سرویس PHP-FPM | Image |
| --- | --- | --- | --- | --- |
| Project A | `site-a.local` | `/var/www/site-a` | `site-a-fpm:9000` | `dockerlab/php:8.3-wordpress` |
| Project B | `site-b.local` | `/var/www/site-b` | `site-b-fpm:9000` | `dockerlab/php:8.5-development` |
| Static Docs | `docs.local` | `/var/www/docs` | بدون PHP | — |

## اتصال و جداسازی یک پروژه

- **اتصال:** فایل `sites/<project>.conf` را اضافه کنید، پوشه پروژه را در مسیر یکسان Mount کنید، PHP-FPM را به شبکه مشترک (یا شبکه اختصاصی متصل به Nginx) وصل کنید و `nginx -t && nginx -s reload` اجرا کنید.
- **جداسازی:** فایل `sites/<project>.conf` را حذف یا تغییرنام دهید و `nginx -s reload` اجرا کنید. سایر پروژه‌ها هیچ قطعی نخواهند داشت.
- **لاگ مستقل:** هر Virtual Host لاگ خود را در `/var/log/nginx/${SITE_SLUG}.access.log` و `${SITE_SLUG}.error.log` می‌نویسد.

</div>
