# Creating Nginx Virtual Hosts (PHP, Static, Reverse Proxy)

[English](#english) | [فارسی](#فارسی)

---

# English

Three ready-to-use templates live in `infrastructure/nginx/templates/`:

1. **`php-site.conf.template`**: PHP projects (WordPress, Laravel, custom PHP).
2. **`static-site.conf.template`**: HTML/CSS/JS sites (with `TRY_FILES_FALLBACK==404` or `/index.html` for SPAs).
3. **`reverse-proxy.conf.template`**: Proxying to other HTTP/WebSocket services.

## Example: Rendering a Virtual Host with `envsubst`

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

Then validate and reload with zero downtime:

```bash
docker exec dockerlab-nginx nginx -t
docker exec dockerlab-nginx nginx -s reload
```

> `sites/*.conf` files are in `.gitignore` so local project configs do not conflict in Git.

---

<div dir="rtl" align="right">

# فارسی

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

</div>
