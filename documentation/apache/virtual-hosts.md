# Managing Apache Virtual Hosts

[English](#english) | [فارسی](#فارسی)

---

# English

Three ready-to-use templates live in `infrastructure/apache/templates/`:

- `php-site.conf.template` (full support for PHP-FPM, `.htaccess`, `PATH_INFO`, and optional HTTPS)
- `static-site.conf.template` (HTML/CSS/JS sites without PHP)
- `reverse-proxy.conf.template` (HTTP + WebSocket upgrade + forwarded headers)

## Enable a New Site

Place the rendered file in `infrastructure/apache/sites/<slug>.conf`, then reload with no rebuild required:

```bash
docker exec dockerlab-apache httpd -t
docker exec dockerlab-apache httpd -k graceful
```

## Disable / Remove a Site

Delete `sites/<slug>.conf` or rename it to `.conf.disabled`, then run `httpd -k graceful`.

---

<div dir="rtl" align="right">

# فارسی

سه Template آماده در `infrastructure/apache/templates/`:

- `php-site.conf.template` (پشتیبانی کامل از PHP-FPM، `.htaccess`، `PATH_INFO` و HTTPS اختیاری)
- `static-site.conf.template` (سایت‌های HTML/CSS/JS بدون PHP)
- `reverse-proxy.conf.template` (HTTP + WebSocket Upgrade + Forwarded Headers)

## فعال‌سازی یک سایت جدید

فایل ساخته‌شده از Template را داخل `infrastructure/apache/sites/<slug>.conf` قرار دهید، سپس بدون نیاز به Rebuild:

```bash
docker exec dockerlab-apache httpd -t
docker exec dockerlab-apache httpd -k graceful
```

## غیرفعال‌سازی / حذف یک سایت

فایل `sites/<slug>.conf` را حذف کنید یا پسوندش را به `.conf.disabled` تغییر دهید و `httpd -k graceful` بزنید.

</div>
