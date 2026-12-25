# معماری Apache مستقل در DockerLab

در DockerLab، Apache یک وب‌سرور و FastCGI Proxy **کاملاً مستقل و بدون PHP** است (`dockerlab/apache:stable` مبتنی بر `httpd:2.4.72-alpine`).

## اصول طراحی

- **فاقد PHP و `mod_php`:** هرگز از `php:apache` یا `wordpress:phpX-apache` استفاده نمی‌شود.
- **`mpm_event`:** مناسب برای معماری Async با PHP-FPM خارجی.
- **پشتیبانی از `.htaccess`:** در Template پروژه‌های PHP، `AllowOverride All` فعال است (نیاز اصلی بسیاری از پروژه‌های WordPress و Laravel).
- **هم‌زیستی با Nginx:** روی پورت‌های مستقل `8082` (HTTP) و `8444` (HTTPS) اجرا می‌شود تا هم‌زمان با Nginx (`8088` / `8443`) بدون تداخل کار کند.

## ساختار پوشه‌ها

```text
infrastructure/apache/
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── .dockerignore
├── manifests/apache.json
├── config/      # httpd.conf, ports.conf, mpm.conf, security.conf, headers.conf, ssl.conf, logging.conf, compression.conf
├── modules/     # enabled.conf (لیست حداقلی ماژول‌ها)
├── snippets/    # security-headers.conf, deny-hidden-files.conf, cache-static.conf
├── templates/   # php-site.conf.template, static-site.conf.template, reverse-proxy.conf.template
├── conf.d/      # 00-default-health.conf (/healthz + catch-all 404)
├── sites/       # فایل‌های *.conf پروژه‌ها (read-only mount)
├── ssl/         # گواهی‌های محلی (هرگز Commit نمی‌شوند)
└── scripts/     # common.sh, build.sh, inspect.sh, test.sh
```
