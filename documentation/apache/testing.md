# Apache Real-World Test Scenarios & Results

[English](#english) | [فارسی](#فارسی)

---

# English

Executed with `./scripts/test.sh` against real containers (legacy `httpd:2.4.72-alpine` → `dockerlab/apache:stable` image build; `v2.0.0` templates mount the same base configs read-only onto pinned `httpd:*-alpine`):

- **Build & Reuse:** Built and reused with hash `a719fa336394`.
- **No PHP / No `mod_php`:** Confirmed absence of the `php` binary and `mod_php` module.
- **Healthcheck & Unknown Host:** `/healthz` = `200 OK`, `Host: unknown.local` = `404`.
- **Static Site:** HTML response, `X-Content-Type-Options: nosniff`, blocked `/.env` and `/uploads/shell.php` (`403`).
- **PHP-FPM 8.3 / 8.4 / 8.5 + Multi-Project + `PATH_INFO`:** Concurrent `site-a.local` (`8.3.38` + `PATH_INFO=/hello/world`), `site-b.local` (`8.5.14`), and `site-c.local` (`8.4.29`).
- **Reverse Proxy:** Properly forwarded `Host` and `X-Forwarded-Proto`.
- **Security Blocking:** Blocked `/.env`, `/.git/config`, `/composer.json`, `/composer.lock`, `/wp-config.php`, `/uploads/evil.php`, `/uploads/evil.php/extra`, and `/storage/app/public/evil.php` (`403`).
- **Upstream Isolation:** Stopping `php85` made `site-b.local` return `500` (DNS failure in `mod_proxy_fcgi`) while `site-a.local` stayed `200`.
- **Graceful Reload & Restart:** Both `httpd -k graceful` and `docker restart` succeeded without errors.
- **Network Isolation:** `php83` on network A could not reach `php85` on network B.
- **Nginx Coexistence:** Apache (`127.0.0.1:8082`) and Nginx (`127.0.0.1:8088`) ran concurrently without port conflicts.

---

<div dir="rtl" align="right">

# فارسی

اجراشده با `./scripts/test.sh` روی کانتینرهای واقعی (`httpd:2.4.72-alpine` → ساخت legacy `dockerlab/apache:stable`؛ قالب‌های `v2.0.0` همین تنظیمات پایه را به‌صورت read-only روی `httpd:*-alpine` پین‌شده مانت می‌کنند):

- **Build & Reuse:** ساخت و استفاده مجدد با Hash `a719fa336394`.
- **No PHP / No `mod_php`:** تأیید نبود باینری `php` و نبود ماژول `mod_php`.
- **Healthcheck & Unknown Host:** `/healthz` = `200 OK`، `Host: unknown.local` = `404`.
- **Static Site:** پاسخ HTML، `X-Content-Type-Options: nosniff`، مسدودسازی `/.env` و `/uploads/shell.php` (`403`).
- **PHP-FPM 8.3 / 8.4 / 8.5 + Multi-Project + `PATH_INFO`:** اجرای هم‌زمان `site-a.local` (`8.3.38` + `PATH_INFO=/hello/world`)، `site-b.local` (`8.5.14`)، `site-c.local` (`8.4.29`).
- **Reverse Proxy:** فوروارد صحیح `Host` و `X-Forwarded-Proto`.
- **Security Blocking:** مسدودسازی `/.env`، `/.git/config`، `/composer.json`، `/composer.lock`، `/wp-config.php`، `/uploads/evil.php`، `/uploads/evil.php/extra`، `/storage/app/public/evil.php` (`403`).
- **Upstream Isolation:** با توقف `php85`، `site-b.local` = `500` (شکست DNS در `mod_proxy_fcgi`) و `site-a.local` = `200`.
- **Graceful Reload & Restart:** `httpd -k graceful` و `docker restart` هر دو بدون خطا.
- **Network Isolation:** `php83` روی شبکه A به `php85` روی شبکه B دسترسی نداشت.
- **Coexistence با Nginx:** اجرای هم‌زمان Apache (`127.0.0.1:8082`) و Nginx (`127.0.0.1:8088`) بدون تداخل پورت.

</div>
