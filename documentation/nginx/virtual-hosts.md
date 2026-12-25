# ساخت Virtual Host (PHP، Static، Reverse Proxy)

سه Template آماده داخل `infrastructure/nginx/templates/` قرار دارند:

1. **`php-site.conf.template`**: برای پروژه‌های PHP (وردپرس، لاراول، PHP سفارشی).
2. **`static-site.conf.template`**: برای سایت‌های HTML/CSS/JS (با `TRY_FILES_FALLBACK==404` یا `/index.html` برای SPA).
3. **`reverse-proxy.conf.template`**: برای پراکسی به سرویس‌های HTTP/WebSocket دیگر.

## مثال ساخت Virtual Host از Template (با `envsubst`)

```bash
export SERVER_NAME=site-a.local
export SITE_SLUG=site-a
export DOCUMENT_ROOT=/var/www/site-a
export PHP_FPM_HOST=site-a-fpm
export PHP_FPM_PORT=9000
export CLIENT_MAX_BODY=64M

envsubst '${SERVER_NAME} ${SITE_SLUG} ${DOCUMENT_ROOT} ${PHP_FPM_HOST} ${PHP_FPM_PORT} ${CLIENT_MAX_BODY}' \
  < infrastructure/nginx/templates/php-site.conf.template \
  > infrastructure/nginx/sites/site-a.conf
```

سپس تست و Reload بدون قطعی:

```bash
docker exec dockerlab-nginx nginx -t
docker exec dockerlab-nginx nginx -s reload
```

> فایل‌های `sites/*.conf` در `.gitignore` قرار دارند تا پیکربندی پروژه‌های محلی هر کاربر روی Git تداخل ایجاد نکند.
