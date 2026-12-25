# ساختار تنظیمات و Snippetها

## فایل‌های `config/` (بارگذاری‌شده در سطح `http`)

| فایل | نقش |
| --- | --- |
| `nginx.conf` | تنظیمات اصلی (`worker_processes auto`، لاگ stdout/stderr، `client_max_body_size 64M`، Timeoutها، نقشه WebSocket Upgrade) |
| `mime.types` | انواع MIME استاندارد کپی‌شده از `nginx:1.30.9-alpine` |
| `security.conf` | `server_tokens off`، `autoindex off`، `port_in_redirect off`، `absolute_redirect off` |
| `gzip.conf` | فشرده‌سازی سطح ۵ برای HTML/CSS/JS/JSON/SVG/WASM/Fonts |
| `fastcgi.conf` | Bufferها و Timeoutهای FastCGI سازگار با PHP-FPM 8.3/8.4/8.5 و حذف `X-Powered-By` |
| `proxy.conf` | `proxy_http_version 1.1`، Bufferها، Timeoutها و Forwarded Headerهای پیش‌فرض |

## فایل‌های `snippets/` (قابل استفاده در Virtual Hostها)

| فایل | نقش |
| --- | --- |
| `fastcgi-php.conf` | پردازش `.php` با `fastcgi_split_path_info`، `try_files $fastcgi_script_name =404`، `SCRIPT_FILENAME`، `PATH_INFO` و `HTTP_PROXY ""` |
| `security-headers.conf` | `X-Content-Type-Options`، `X-Frame-Options`، `Referrer-Policy`، `Permissions-Policy` |
| `deny-hidden-files.conf` | مسدودسازی dotfiles (جز `.well-known`)، فایل‌های حساس (`.env`, `.git`, `composer.json`, `wp-config.php`, `artisan`, `.sql`, ...) و **اجرای PHP در مسیرهای `uploads/`، `files/` و `storage/app/public/`** |
| `cache-static.conf` | کش ۷ روزه فایل‌های استاتیک + تکرار `security-headers.conf` (به‌خاطر رفتار Override شدن `add_header` در Nginx) |
| `gzip.conf` | فعال‌سازی gzip در سطح `server` |
| `ssl-params.conf` | تنظیمات مدرن TLS 1.2/1.3 برای HTTPS محلی |
