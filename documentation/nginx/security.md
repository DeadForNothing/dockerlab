# Nginx Security in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

Default security settings protect real deployments without breaking **WordPress** or **Laravel**:

- **`server_tokens off`** and **`autoindex off`**: hides the Nginx version and disables directory listings.
- **Removes `X-Powered-By`** in `config/fastcgi.conf`.
- **Blocks hidden and sensitive files (`snippets/deny-hidden-files.conf`)**: `.env`, `.git` (and `/.git/config`), `.htaccess`, `.sql`, `.bak`, `composer.json`, `composer.lock`, `wp-config.php`, `wp-config-sample.php`, `wp-config-docker.php`, and `artisan` (with `.well-known` allowed).
- **Blocks PHP execution in upload directories**: `/uploads/`, `/files/`, and `/storage/app/public/` return `403` for `.php` requests (including `PATH_INFO` variants like `/uploads/shell.php/x`).
- **Order-safe:** `php-site.conf.template` includes `deny-hidden-files.conf` before `location ~ \.php$` so dangerous requests never reach PHP-FPM.
- **Security headers (`snippets/security-headers.conf`)**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, and `Permissions-Policy`.
- **Catch-all 404:** Requests with unknown `Host` headers return `404` instead of routing to another site.
- **Request body limit:** defaults to `client_max_body_size 64M` (configurable per virtual host).
- **Blocks `HTTP_PROXY` (httpoxy protection):** in `snippets/fastcgi-php.conf`.

---

<div dir="rtl" align="right">

# فارسی

تنظیمات امنیتی پیش‌فرض طوری طراحی شده‌اند که هم محافظت واقعی ایجاد کنند و هم پروژه‌های **WordPress** و **Laravel** را خراب نکنند:

- **`server_tokens off`** و **`autoindex off`**: جلوگیری از افشای نسخه Nginx و فهرست‌کردن فایل‌های پوشه.
- **حذف `X-Powered-By`** در `config/fastcgi.conf`.
- **مسدودسازی فایل‌های مخفی و حساس (`snippets/deny-hidden-files.conf`)**: `.env`، `.git` (و `/.git/config`)، `.htaccess`، `.sql`، `.bak`، `composer.json`، `composer.lock`، `wp-config.php`، `wp-config-sample.php`، `wp-config-docker.php`، `artisan` (با استثنای `.well-known`).
- **مسدودسازی اجرای PHP در پوشه‌های آپلود**: مسیرهای `/uploads/`، `/files/` و `/storage/app/public/` برای فایل‌های `.php` (حتی با پسوند `PATH_INFO` مثل `/uploads/shell.php/x`) پاسخ `403` می‌دهند.
- **Order-safe:** در `php-site.conf.template` ابتدا `deny-hidden-files.conf` و سپس `location ~ \.php$` قرار دارد تا درخواست‌های خطرناک هرگز به PHP-FPM نرسند.
- **Headerهای امنیتی (`snippets/security-headers.conf`)**: `X-Content-Type-Options: nosniff`، `X-Frame-Options: SAMEORIGIN`، `Referrer-Policy` و `Permissions-Policy`.
- **Catch-all 404:** درخواست با `Host` ناشناس پاسخ `404` می‌گیرد و به سایت دیگری Route نمی‌شود.
- **محدودیت حجم درخواست:** پیش‌فرض `client_max_body_size 64M` (قابل تنظیم در هر Virtual Host).
- **بلاک‌کردن `HTTP_PROXY` (محافظت httpoxy):** در `snippets/fastcgi-php.conf`.

</div>
