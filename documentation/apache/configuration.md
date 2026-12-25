# Apache Configuration, Modules & Snippets

[English](#english) | [فارسی](#فارسی)

---

# English

## Enabled Modules (`modules/enabled.conf`)

Only 25 essential shared modules are loaded (alongside static `core`, `so`, and `http`):
`mpm_event`, `unixd`, `authn_core`, `authz_core`, `authz_host`, `log_config`, `env`, `setenvif`, `mime`, `dir`, `alias`, `reqtimeout`, `allowmethods`, `headers`, `filter`, `deflate`, `expires`, `rewrite`, `proxy`, `proxy_fcgi`, `proxy_http`, `proxy_wstunnel`, `socache_shmcb`, `ssl`, `http2`.

Unnecessary modules such as `mod_php`, `mod_autoindex`, `mod_cgi`, `mod_dav`, `mod_info`, and `mod_userdir` are **not** loaded.

## `config/` Files

| File | Role |
| --- | --- |
| `httpd.conf` | Main config (`ServerRoot /usr/local/apache2`, `User www-data`, default `AllowOverride none`) |
| `ports.conf` | `Listen 80` and `Listen 443` (when `mod_ssl` is loaded) |
| `mpm.conf` | `mpm_event` tuning for external PHP-FPM |
| `security.conf` | `ServerTokens Prod`, `ServerSignature Off`, `TraceEnable Off`, `LimitRequestBody 64M`, `AllowMethods`, `Options -Indexes` |
| `headers.conf` | `RequestHeader unset Proxy early` (httpoxy) and `Header unset X-Powered-By` |
| `ssl.conf` | Modern TLS 1.2/1.3 + `h2 http/1.1` (no keys/certs baked into the image) |
| `logging.conf` | Structured logs to stdout/stderr with `env=!dontlog` for `/healthz` |
| `compression.conf` | `mod_deflate` compression |

> **v2.0.0 note:** In `v2.0.0` templates, `config/`, `modules/`, `snippets/`, `conf.d/`, and `htdocs/healthz` are mounted read-only (`:ro`) directly onto official pinned `httpd:*-alpine` images; legacy `dockerlab/apache:stable` images remain supported for older projects.

---

<div dir="rtl" align="right">

# فارسی

## ماژول‌های فعال (`modules/enabled.conf`)

فقط ۲۵ ماژول ضروری Shared (به همراه `core`، `so` و `http` به‌صورت Static) بارگذاری می‌شوند:
`mpm_event`, `unixd`, `authn_core`, `authz_core`, `authz_host`, `log_config`, `env`, `setenvif`, `mime`, `dir`, `alias`, `reqtimeout`, `allowmethods`, `headers`, `filter`, `deflate`, `expires`, `rewrite`, `proxy`, `proxy_fcgi`, `proxy_http`, `proxy_wstunnel`, `socache_shmcb`, `ssl`, `http2`.

ماژول‌های غیرضروری مثل `mod_php`، `mod_autoindex`، `mod_cgi`، `mod_dav`، `mod_info` و `mod_userdir` بارگذاری **نمی‌شوند**.

## فایل‌های `config/`

| فایل | نقش |
| --- | --- |
| `httpd.conf` | تنظیمات اصلی (`ServerRoot /usr/local/apache2`، `User www-data`، `AllowOverride none` پیش‌فرض) |
| `ports.conf` | `Listen 80` و `Listen 443` (وقتی `mod_ssl` بارگذاری است) |
| `mpm.conf` | تنظیمات `mpm_event` برای اجرای بهینه همراه PHP-FPM |
| `security.conf` | `ServerTokens Prod`، `ServerSignature Off`، `TraceEnable Off`، `LimitRequestBody 64M`، `AllowMethods`، `Options -Indexes` |
| `headers.conf` | `RequestHeader unset Proxy early` (httpoxy) و `Header unset X-Powered-By` |
| `ssl.conf` | TLS 1.2/1.3 مدرن + `h2 http/1.1` (بدون کلید/گواهی داخل Image) |
| `logging.conf` | لاگ ساختاریافته به stdout/stderr با `env=!dontlog` برای `/healthz` |
| `compression.conf` | فشرده‌سازی `mod_deflate` |

> **نکته `v2.0.0`:** در قالب‌های `v2.0.0`، پوشه‌ها و فایل‌های `config/`، `modules/`، `snippets/`، `conf.d/` و `htdocs/healthz` به‌صورت read-only (`:ro`) روی Image رسمی و پین‌شده `httpd:*-alpine` مانت می‌شوند؛ Image قدیمی `dockerlab/apache:stable` همچنان برای پروژه‌های قدیمی‌تر پشتیبانی می‌شود.

</div>
