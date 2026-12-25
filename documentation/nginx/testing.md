# سناریوها و نتایج تست واقعی Nginx

اجراشده روی کانتینرهای واقعی پس از اصلاح `PATH_INFO` (باگ Regex `location ~ \.php$` و بازنشانی `$fastcgi_path_info` توسط `try_files` — Nginx #321) و تقویت `deny-hidden-files.conf` (تاریخ: `2026-12-25`، Hash جدید: `74b29afe8509`):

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
| Audit 12. فایل‌های حساس و Cache | **PASS** | `/.env`, `/.git/config`, `/composer.json`, `/composer.lock`, `/wp-config.php`, `/uploads/bad.php`, `/storage/app/public/bad.php` → `403`؛ عدم نمایش Directory Listing؛ حفظ `Cache-Control` + `nosniff` |
| Audit 13. تغییر IP هنگام بازسازی PHP-FPM | **PASS** | IP از `172.18.0.2` به `172.18.0.4` تغییر کرد و Nginx بدون Restart پاسخ `200` داد |
| HTTPS (mkcert) | **SKIP** | گواهی در `ssl/` قرار ندارد (تنظیمات آماده است) |
