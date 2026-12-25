# ساختار تنظیمات، ماژول‌ها و Snippetها

## ماژول‌های فعال (`modules/enabled.conf`)

فقط ۲۵ ماژول ضروری Shared (به همراه `core`, `so`, `http` Static) بارگذاری می‌شوند:
`mpm_event`, `unixd`, `authn_core`, `authz_core`, `authz_host`, `log_config`, `env`, `setenvif`, `mime`, `dir`, `alias`, `reqtimeout`, `allowmethods`, `headers`, `filter`, `deflate`, `expires`, `rewrite`, `proxy`, `proxy_fcgi`, `proxy_http`, `proxy_wstunnel`, `socache_shmcb`, `ssl`, `http2`.

ماژول‌های غیرضروری مثل `mod_php`، `mod_autoindex`، `mod_cgi`، `mod_dav`، `mod_info` و `mod_userdir` بارگذاری **نمی‌شوند**.

## فایل‌های `config/`

| فایل | نقش |
| --- | --- |
| `httpd.conf` | تنظیمات اصلی (`ServerRoot /usr/local/apache2`, `User www-data`, `AllowOverride none` پیش‌فرض) |
| `ports.conf` | `Listen 80` و `Listen 443` (وقتی `mod_ssl` بارگذاری است) |
| `mpm.conf` | تنظیمات `mpm_event` برای اجرای بهینه همراه PHP-FPM |
| `security.conf` | `ServerTokens Prod`, `ServerSignature Off`, `TraceEnable Off`, `LimitRequestBody 64M`, `AllowMethods`, `Options -Indexes` |
| `headers.conf` | `RequestHeader unset Proxy early` (httpoxy) و `Header unset X-Powered-By` |
| `ssl.conf` | TLS 1.2/1.3 مدرن + `h2 http/1.1` (بدون کلید/گواهی داخل Image) |
| `logging.conf` | لاگ ساختاریافته به stdout/stderr با `env=!dontlog` برای `/healthz` |
| `compression.conf` | فشرده‌سازی `mod_deflate` |
