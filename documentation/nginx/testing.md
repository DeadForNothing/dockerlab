# Nginx Real-World Test Scenarios & Results

[English](#english) | [فارسی](#فارسی)

---

# English

Executed against real containers after fixing `PATH_INFO` (the `location ~ \.php$` regex and `try_files` resetting `$fastcgi_path_info` — Nginx #321) and hardening `deny-hidden-files.conf` (date: `2026-12-25`, new hash: `74b29afe8509`; `v2.0.0` templates mount these same base configs read-only onto pinned `nginx:*-alpine` images while legacy `dockerlab/nginx:stable` remains supported):

| Test | Result | Actual Details |
| --- | --- | --- |
| 1. Build, Version, No-PHP, `nginx -t` | **PASS** | `nginx/1.30.9`, no PHP, `Hash 74b29afe8509` |
| 1b. Healthcheck & Catch-all 404 | **PASS** | `/healthz` → `200 OK`, `Host: unknown.local` → `404` |
| 2. Static Website + Security | **PASS** | HTML `200`, `/.env` → `403`, `/uploads/shell.php` → `403`, `X-Content-Type-Options: nosniff` |
| 3. Reverse Proxy | **PASS** | `PROXY_OK\|host=proxy.local\|xfp=http` |
| 4. PHP-FPM 8.3 | **PASS** | `site-a.local` → `PHP=8.3.38` + blocked `/.env` and `/uploads/evil.php` (`403`) |
| 5. PHP-FPM 8.5 | **PASS** | `site-b.local` → `PHP=8.5.14` |
| 6. All PHP Profiles (on 8.4) | **PASS** | `base`, `wordpress`, `redis`, `imagick`, `development`, `full` all responded via Nginx |
| 7. Concurrent Multi-Project | **PASS** | `site-a.local` (`8.3.38`), `site-b.local` (`8.5.14`), and `site-84.local` (`8.4.29 full`) simultaneously |
| 8. Upstream/Config Isolation | **PASS** | Stopping `php85` made `site-b.local` return `502` while `site-a.local` stayed `8.3.38` |
| 9. Network Isolation | **PASS** | `php83` (network A) could not reach `php85` (network B) |
| 10. Restart Resilience | **PASS** | Both sites responded again after `docker restart` |
| Audit 11. Real `PATH_INFO` | **PASS** | `/index.php/hello/world` → `PATH_INFO=/hello/world` |
| Audit 12. Sensitive Files & Cache | **PASS** | `/.env`, `/.git/config`, `/composer.json`, `/composer.lock`, `/wp-config.php`, `/uploads/bad.php`, `/storage/app/public/bad.php` → `403`; no directory listing; kept `Cache-Control` + `nosniff` |
| Audit 13. IP Change on PHP-FPM Recreate | **PASS** | IP changed from `172.18.0.2` to `172.18.0.4` and Nginx returned `200` without restart |
| HTTPS (mkcert) | **SKIP** | No certificate placed in `ssl/` (configuration is ready) |

---

<div dir="rtl" align="right">

# فارسی

اجراشده روی کانتینرهای واقعی پس از اصلاح `PATH_INFO` (باگ Regex `location ~ \.php$` و بازنشانی `$fastcgi_path_info` توسط `try_files` — Nginx #321) و تقویت `deny-hidden-files.conf` (تاریخ: `2026-12-25`، Hash جدید: `74b29afe8509`؛ قالب‌های `v2.0.0` همین تنظیمات پایه را به‌صورت read-only روی `nginx:*-alpine` پین‌شده مانت می‌کنند و Image قدیمی `dockerlab/nginx:stable` نیز همچنان پشتیبانی می‌شود):

| تست | نتیجه | جزییات واقعی |
| --- | --- | --- |
| 1. Build, Version, No-PHP, `nginx -t` | **PASS** | `nginx/1.30.9`، بدون PHP، `Hash 74b29afe8509` |
| 1b. Healthcheck و Catch-all 404 | **PASS** | `/healthz` → `200 OK`، `Host: unknown.local` → `404` |
| 2. Static Website + Security | **PASS** | HTML `200`، `/.env` → `403`، `/uploads/shell.php` → `403`، `X-Content-Type-Options: nosniff` |
| 3. Reverse Proxy | **PASS** | `PROXY_OK\|host=proxy.local\|xfp=http` |
| 4. PHP-FPM 8.3 | **PASS** | `site-a.local` → `PHP=8.3.38` + مسدودسازی `/.env` و `/uploads/evil.php` (`403`) |
| 5. PHP-FPM 8.5 | **PASS** | `site-b.local` → `PHP=8.5.14` |
| 6. تمام Profileهای PHP (روی 8.4) | **PASS** | `base`، `wordpress`، `redis`، `imagick`، `development`، `full` همگی از طریق Nginx پاسخ دادند |
| 7. Multi-Project هم‌زمان | **PASS** | `site-a.local` (`8.3.38`)، `site-b.local` (`8.5.14`) و `site-84.local` (`8.4.29 full`) هم‌زمان |
| 8. Upstream/Config Isolation | **PASS** | با توقف `php85`، `site-b.local` پاسخ `502` داد و `site-a.local` بدون خطا `8.3.38` باقی ماند |
| 9. Network Isolation | **PASS** | `php83` (شبکه A) به `php85` (شبکه B) دسترسی نداشت |
| 10. Restart Resilience | **PASS** | پس از `docker restart` هر دو سایت مجدداً پاسخ دادند |
| Audit 11. `PATH_INFO` واقعی | **PASS** | `/index.php/hello/world` → `PATH_INFO=/hello/world` |
| Audit 12. فایل‌های حساس و Cache | **PASS** | `/.env`، `/.git/config`، `/composer.json`، `/composer.lock`، `/wp-config.php`، `/uploads/bad.php`، `/storage/app/public/bad.php` → `403`؛ عدم نمایش Directory Listing؛ حفظ `Cache-Control` + `nosniff` |
| Audit 13. تغییر IP هنگام بازسازی PHP-FPM | **PASS** | IP از `172.18.0.2` به `172.18.0.4` تغییر کرد و Nginx بدون Restart پاسخ `200` داد |
| HTTPS (mkcert) | **SKIP** | گواهی در `ssl/` قرار ندارد (تنظیمات آماده است) |

</div>
