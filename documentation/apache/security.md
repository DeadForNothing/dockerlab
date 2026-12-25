# Apache Security in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

- `ServerTokens Prod`, `ServerSignature Off`, and `TraceEnable Off`.
- `Options -Indexes +FollowSymLinks` (disables directory listing).
- `AllowMethods GET HEAD POST PUT PATCH DELETE OPTIONS`.
- `LimitRequestBody 67108864` (64M) and `RequestReadTimeout` for Slowloris protection.
- Strips `Proxy` early (`httpoxy`) and removes `X-Powered-By`.
- Blocks dotfiles (except `.well-known`), `.env`, `.git`, `composer.json`/`composer.lock`, `wp-config(-sample|-docker)?.php`, and `artisan`.
- **Blocks PHP execution inside `uploads/`, `files/`, and `storage/app/public/` using `<LocationMatch>`** (cannot be bypassed by an `.htaccess` placed inside `uploads/`).
- No `HSTS` in local development so plain HTTP sites continue working.
- Default catch-all virtual host returns `404` for unknown `Host` headers.

---

<div dir="rtl" align="right">

# فارسی

- `ServerTokens Prod`، `ServerSignature Off` و `TraceEnable Off`.
- `Options -Indexes +FollowSymLinks` (غیرفعال‌سازی Directory Listing).
- `AllowMethods GET HEAD POST PUT PATCH DELETE OPTIONS`.
- `LimitRequestBody 67108864` (64M) و `RequestReadTimeout` برای مقابله با Slowloris.
- حذف `Proxy` early (`httpoxy`) و `X-Powered-By`.
- مسدودسازی dotfiles (جز `.well-known`)، `.env`، `.git`، `composer.json`/`composer.lock`، `wp-config(-sample|-docker)?.php` و `artisan`.
- **مسدودسازی اجرای PHP در `uploads/`، `files/` و `storage/app/public/` با `<LocationMatch>`** (حتی اگر داخل `uploads/` یک `.htaccess` قرار داشته باشد نمی‌تواند آن را دور بزند).
- بدون `HSTS` در محیط توسعه محلی تا سایت‌های HTTP دچار مشکل نشوند.
- Catch-all پیش‌فرض برای `Host` ناشناس پاسخ `404` برمی‌گرداند.

</div>
