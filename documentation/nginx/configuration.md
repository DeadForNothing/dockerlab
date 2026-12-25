# Nginx Configuration & Snippets

[English](#english) | [فارسی](#فارسی)

---

# English

## `config/` Files (Loaded at `http` Level)

| File | Role |
| --- | --- |
| `nginx.conf` | Core settings (`worker_processes auto`, stdout/stderr logs, `client_max_body_size 64M`, timeouts, WebSocket upgrade map) |
| `mime.types` | Standard MIME types copied from `nginx:1.30.9-alpine` |
| `security.conf` | `server_tokens off`, `autoindex off`, `port_in_redirect off`, `absolute_redirect off` |
| `gzip.conf` | Level-5 compression for HTML/CSS/JS/JSON/SVG/WASM/fonts |
| `fastcgi.conf` | FastCGI buffers and timeouts compatible with PHP-FPM 8.3/8.4/8.5, hides `X-Powered-By` |
| `proxy.conf` | `proxy_http_version 1.1`, buffers, timeouts, and default forwarded headers |

## `snippets/` Files (Included by Virtual Hosts)

| File | Role |
| --- | --- |
| `fastcgi-php.conf` | Handles `.php` with `fastcgi_split_path_info`, `try_files $fastcgi_script_name =404`, `SCRIPT_FILENAME`, `PATH_INFO`, and `HTTP_PROXY ""` |
| `security-headers.conf` | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` |
| `deny-hidden-files.conf` | Blocks dotfiles (except `.well-known`), sensitive files (`.env`, `.git`, `composer.json`, `wp-config.php`, `artisan`, `.sql`, etc.), and **PHP execution under `uploads/`, `files/`, and `storage/app/public/`** |
| `cache-static.conf` | 7-day static caching + repeats `security-headers.conf` (due to Nginx `add_header` override behavior) |
| `gzip.conf` | Enables gzip at the `server` level |
| `ssl-params.conf` | Modern TLS 1.2/1.3 settings for local HTTPS |

> **v2.0.0 note:** In `v2.0.0` templates, `config/`, `snippets/`, and `conf.d/` are mounted read-only (`:ro`) directly onto official pinned `nginx:*-alpine` images; legacy `dockerlab/nginx:stable` images remain supported for older projects.

---

<div dir="rtl" align="right">

# فارسی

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
| `deny-hidden-files.conf` | مسدودسازی dotfiles (جز `.well-known`)، فایل‌های حساس (`.env`، `.git`، `composer.json`، `wp-config.php`، `artisan`، `.sql`، ...) و **اجرای PHP در مسیرهای `uploads/`، `files/` و `storage/app/public/`** |
| `cache-static.conf` | کش ۷ روزه فایل‌های استاتیک + تکرار `security-headers.conf` (به‌خاطر رفتار Override شدن `add_header` در Nginx) |
| `gzip.conf` | فعال‌سازی gzip در سطح `server` |
| `ssl-params.conf` | تنظیمات مدرن TLS 1.2/1.3 برای HTTPS محلی |

> **نکته `v2.0.0`:** در قالب‌های `v2.0.0`، پوشه‌ها و فایل‌های `config/`، `snippets/` و `conf.d/` به‌صورت read-only (`:ro`) روی Image رسمی و پین‌شده `nginx:*-alpine` مانت می‌شوند؛ Image قدیمی `dockerlab/nginx:stable` همچنان برای پروژه‌های قدیمی‌تر پشتیبانی می‌شود.

</div>
