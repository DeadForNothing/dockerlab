# اتصال Nginx به PHP-FPM (نسخه‌های 8.3، 8.4 و 8.5)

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
      - /home/alireza/projects/site-a:/var/www/site-a
    networks:
      - site-a-internal
      - dockerlab-proxy
```

تمام ۱۸ Image استاندارد (`base`، `wordpress`، `redis`، `imagick`، `development`، `full` روی PHP `8.3`، `8.4` و `8.5`) به‌صورت یکسان روی پورت `9000` در دسترس Nginx هستند.
