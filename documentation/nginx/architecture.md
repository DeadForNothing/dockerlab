# Standalone Nginx Architecture in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

## Role & Why Nginx Is Decoupled from PHP

In DockerLab, Nginx is a **fully standalone web server and reverse proxy** based on `nginx:1.30.9-alpine`.

> **v2.0.0 note:** `v2.0.0` project templates mount base configs read-only (`:ro`) onto official pinned `nginx:*-alpine` images (default `nginx:1.30.9-alpine`), while the legacy `dockerlab/nginx:stable` image remains supported for older projects.

Why keep PHP out of Nginx?
- **No duplication:** One lightweight image serves all projects.
- **PHP version flexibility:** Each project independently runs PHP `8.3`, `8.4`, or `8.5` with any profile (`base`, `wordpress`, `redis`, `imagick`, `development`, `full`).
- **Non-PHP workloads:** The same Nginx handles static sites and reverse-proxy backends (Node/Go/Python).
- **Fault isolation:** A stopped or crashing PHP-FPM container never takes down Nginx or other projects.

## Architecture Overview

```text
                Browser
                   │
                   ▼
        Host (127.0.0.1:8088 / 8443)
                   │
                   ▼
     nginx:1.30.9-alpine (:ro configs)
        [legacy: dockerlab/nginx:stable]
        (NO PHP • healthz • SIGQUIT)
                   │
      Docker DNS (127.0.0.11) + Networks
         ┌─────────┼─────────┐
         ▼         ▼         ▼
     Project A  Project B  Project C
      PHP 8.3    PHP 8.5   Static / Proxy
     (:9000)    (:9000)
```

## Directory Structure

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
├── sites/       # project *.conf files (read-only mount)
├── ssl/         # local certs (never committed)
└── scripts/     # common.sh, build.sh, test.sh, inspect.sh
```

---

<div dir="rtl" align="right">

# فارسی

## نقش Nginx و دلیل جداسازی از PHP

در DockerLab، Nginx یک سرویس **وب‌سرور و Reverse Proxy کاملاً مستقل** مبتنی بر `nginx:1.30.9-alpine` است.

> **نکته `v2.0.0`:** قالب‌های `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) روی Image رسمی و پین‌شده `nginx:*-alpine` (پیش‌فرض `nginx:1.30.9-alpine`) مانت می‌کنند؛ Image قدیمی `dockerlab/nginx:stable` همچنان برای پروژه‌های قدیمی‌تر پشتیبانی می‌شود.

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
     nginx:1.30.9-alpine (:ro configs)
        [legacy: dockerlab/nginx:stable]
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

</div>
