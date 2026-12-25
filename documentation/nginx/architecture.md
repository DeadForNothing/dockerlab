# معماری Nginx مستقل در DockerLab

## نقش Nginx و دلیل جداسازی از PHP

در DockerLab، Nginx یک سرویس **وب‌سرور و Reverse Proxy کاملاً مستقل** است (`dockerlab/nginx:stable` مبتنی بر `nginx:1.30.9-alpine`).

چرا Nginx بدون PHP است؟
- **عدم تکرار:** یک Image سبک برای تمام پروژه‌ها کافیست.
- **انعطاف‌پذیری نسخه PHP:** هر پروژه می‌تواند PHP `8.3`، `8.4` یا `8.5` و هر Profile دلخواه (`base`, `wordpress`, `redis`, `imagick`, `development`, `full`) را مستقلاً اجرا کند.
- **پشتیبانی از سرویس‌های غیر PHP:** همان Nginx می‌تواند سایت‌های Static و سرویس‌های Reverse Proxy (مثل Node/Go/Python) را هم سرویس بدهد.
- **ایزوله‌سازی خطا:** توقف یا Crash کردن PHP-FPM یک پروژه، باعث توقف Nginx یا پروژه‌های دیگر نمی‌شود.

## نمای معماری

```text
                Browser
                   │
                   ▼
        Host (127.0.0.1:8088 / 8443)
                   │
                   ▼
        dockerlab/nginx:stable
        (NO PHP • healthz • SIGQUIT)
                   │
      Docker DNS (127.0.0.11) + Networks
         ┌─────────┼─────────┐
         ▼         ▼         ▼
     Project A  Project B  Project C
      PHP 8.3    PHP 8.5   Static / Proxy
     (:9000)    (:9000)
```

## ساختار پوشه‌ها

```text
infrastructure/nginx/
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── .dockerignore
├── manifests/nginx.json
├── config/      # nginx.conf, mime.types, fastcgi.conf, security.conf, gzip.conf, proxy.conf
├── snippets/    # fastcgi-php.conf, security-headers.conf, deny-hidden-files.conf, cache-static.conf, gzip.conf, ssl-params.conf
├── templates/   # php-site.conf.template, static-site.conf.template, reverse-proxy.conf.template
├── conf.d/      # 00-default-health.conf (/healthz + default 404)
├── sites/       # فایل‌های *.conf پروژه‌ها (read-only mount)
├── ssl/         # گواهی‌های محلی (هرگز Commit نمی‌شوند)
└── scripts/     # common.sh, build.sh, test.sh, inspect.sh
```
