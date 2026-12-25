# مدیریت Virtual Hostها در Apache

سه Template آماده در `infrastructure/apache/templates/`:
- `php-site.conf.template` (پشتیبانی کامل از PHP-FPM، `.htaccess`، `PATH_INFO` و HTTPS اختیاری)
- `static-site.conf.template` (سایت‌های HTML/CSS/JS بدون PHP)
- `reverse-proxy.conf.template` (HTTP + WebSocket Upgrade + Forwarded Headers)

## فعال‌سازی یک سایت جدید

فایل ساخته شده از Template را داخل `infrastructure/apache/sites/<slug>.conf` قرار دهید، سپس بدون نیاز به Rebuild:

```bash
docker exec dockerlab-apache httpd -t
docker exec dockerlab-apache httpd -k graceful
```

## غیرفعال‌سازی / حذف یک سایت

فایل `sites/<slug>.conf` را حذف کنید یا پسوندش را به `.conf.disabled` تغییر دهید و `httpd -k graceful` بزنید.
