# سناریوها و نتایج تست واقعی Apache

اجراشده با `./scripts/test.sh` روی کانتینرهای واقعی (`httpd:2.4.72-alpine` → `dockerlab/apache:stable`):

- **Build & Reuse:** ساخت و استفاده مجدد با Hash `a719fa336394`.
- **No PHP / No `mod_php`:** تأیید نبود باینری `php` و نبود ماژول `mod_php`.
- **Healthcheck & Unknown Host:** `/healthz` = `200 OK`، `Host: unknown.local` = `404`.
- **Static Site:** پاسخ HTML، `X-Content-Type-Options: nosniff`، مسدودسازی `/.env` و `/uploads/shell.php` (`403`).
- **PHP-FPM 8.3 / 8.4 / 8.5 + Multi-Project + `PATH_INFO`:** اجرای هم‌زمان `site-a.local` (`8.3.38` + `PATH_INFO=/hello/world`)، `site-b.local` (`8.5.14`)، `site-c.local` (`8.4.29`).
- **Reverse Proxy:** فوروارد صحیح `Host` و `X-Forwarded-Proto`.
- **Security Blocking:** مسدودسازی `/.env`, `/.git/config`, `/composer.json`, `/composer.lock`, `/wp-config.php`, `/uploads/evil.php`, `/uploads/evil.php/extra`, `/storage/app/public/evil.php` (`403`).
- **Upstream Isolation:** با توقف `php85`، `site-b.local` = `500` (شکست DNS در `mod_proxy_fcgi`) و `site-a.local` = `200`.
- **Graceful Reload & Restart:** `httpd -k graceful` و `docker restart` هر دو بدون خطا.
- **Network Isolation:** `php83` روی شبکه A به `php85` روی شبکه B دسترسی نداشت.
- **Coexistence با Nginx:** اجرای هم‌زمان Apache (`127.0.0.1:8082`) و Nginx (`127.0.0.1:8088`) بدون تداخل پورت.
