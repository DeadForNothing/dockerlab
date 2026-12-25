# Connecting Nginx to PHP-FPM (8.3, 8.4 & 8.5)

[English](#english) | [فارسی](#فارسی)

---

# English

## Connection Principles

1. **No hardcoded IPs:** Connects by Docker service name over the shared network (internal port `9000`).
2. **Dynamic DNS resolver:** In `templates/php-site.conf.template`:
   ```nginx
   resolver 127.0.0.11 valid=10s ipv6=off;
   set $php_upstream "${PHP_FPM_HOST}:${PHP_FPM_PORT}";
   ```
   This ensures:
   - Nginx still starts and serves other sites even when one project's PHP-FPM container is stopped.
   - If a PHP-FPM container restarts and gets a new IP, Nginx picks up the new IP within 10 seconds.
3. **Matching mount paths:** Project files must be mounted at the **exact same path** in both containers (for example `/var/www/site-a`).

## Selecting PHP Version & Profile

In each project's `docker-compose.yml`, select the desired PHP runtime image:

```yaml
services:
  site-a-fpm:
    image: dockerlab/php:8.3-wordpress
    volumes:
      - ~/projects/site-a:/var/www/site-a
    networks:
      - site-a-internal
      - dockerlab-proxy
```

All 18 standard images (`base`, `wordpress`, `redis`, `imagick`, `development`, `full` on PHP `8.3`, `8.4`, and `8.5`) expose port `9000` identically to Nginx.

---

<div dir="rtl" align="right">

# فارسی

## اصول اتصال

1. **بدون IP ثابت:** از نام سرویس Docker روی شبکه مشترک (پورت داخلی `9000`) استفاده می‌شود.
2. **Dynamic DNS Resolver:** در `templates/php-site.conf.template`:
   ```nginx
   resolver 127.0.0.11 valid=10s ipv6=off;
   set $php_upstream "${PHP_FPM_HOST}:${PHP_FPM_PORT}";
   ```
   این باعث می‌شود:
   - اگر کانتینر PHP-FPM یک پروژه متوقف باشد، Nginx همچنان بالا بیاید و سایر پروژه‌ها کار کنند.
   - اگر کانتینر PHP-FPM Restart شود و IP جدید بگیرد، Nginx در کمتر از ۱۰ ثانیه IP تازه را می‌گیرد.
3. **مسیر Mount یکسان:** فایل‌های پروژه باید در **هر دو Container** در یک مسیر مشابه Mount شوند (مثلاً `/var/www/site-a`).

## انتخاب نسخه و Profile PHP

در فایل `docker-compose.yml` هر پروژه، کافیست Image موردنظر از فاز ۱ انتخاب شود:

```yaml
services:
  site-a-fpm:
    image: dockerlab/php:8.3-wordpress
    volumes:
      - ~/projects/site-a:/var/www/site-a
    networks:
      - site-a-internal
      - dockerlab-proxy
```

تمام ۱۸ Image استاندارد (`base`، `wordpress`، `redis`، `imagick`، `development`، `full` روی PHP `8.3`، `8.4` و `8.5`) به‌صورت یکسان روی پورت `9000` در دسترس Nginx هستند.

</div>
