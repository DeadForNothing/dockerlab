# امنیت Apache در DockerLab

- `ServerTokens Prod`، `ServerSignature Off` و `TraceEnable Off`.
- `Options -Indexes +FollowSymLinks` (غیرفعال‌سازی Directory Listing).
- `AllowMethods GET HEAD POST PUT PATCH DELETE OPTIONS`.
- `LimitRequestBody 67108864` (64M) و `RequestReadTimeout` برای مقابله با Slowloris.
- حذف `Proxy` early (`httpoxy`) و `X-Powered-By`.
- مسدودسازی dotfiles (جز `.well-known`)، `.env`، `.git`، `composer.json`/`composer.lock`، `wp-config(-sample|-docker)?.php` و `artisan`.
- **مسدودسازی اجرای PHP در `uploads/`، `files/` و `storage/app/public/` با `<LocationMatch>`** (حتی اگر داخل `uploads/` یک `.htaccess` قرار داشته باشد نمی‌تواند آن را دور بزند).
- بدون `HSTS` در محیط توسعه محلی تا سایت‌های HTTP دچار مشکل نشوند.
- Catch-all پیش‌فرض برای `Host` ناشناس پاسخ `404` برمی‌گرداند.
