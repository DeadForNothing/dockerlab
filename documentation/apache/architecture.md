# Standalone Apache Architecture in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

In DockerLab, Apache is a **standalone, PHP-free web server and FastCGI proxy** based on `httpd:2.4.72-alpine`.

> **v2.0.0 note:** `v2.0.0` project templates mount base configs read-only (`:ro`) onto official pinned `httpd:*-alpine` images (default `httpd:2.4.72-alpine`), while the legacy `dockerlab/apache:stable` image remains supported for older projects.

## Design Principles

- **No PHP or `mod_php`:** Never uses `php:apache` or `wordpress:phpX-apache`.
- **`mpm_event`:** Tuned for async operation with external PHP-FPM.
- **`.htaccess` support:** PHP project templates enable `AllowOverride All` (required by many WordPress and Laravel apps).
- **Nginx coexistence:** Listens on separate host ports `8082` (HTTP) and `8444` (HTTPS) to run alongside Nginx (`8088` / `8443`) with no conflicts.

## Directory Structure

```text
infrastructure/apache/
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── .dockerignore
├── manifests/apache.json
├── config/      # httpd.conf, ports.conf, mpm.conf, security.conf, headers.conf, ssl.conf, logging.conf, compression.conf
├── modules/     # enabled.conf (minimal module list)
├── snippets/    # security-headers.conf, deny-hidden-files.conf, cache-static.conf
├── templates/   # php-site.conf.template, static-site.conf.template, reverse-proxy.conf.template
├── conf.d/      # 00-default-health.conf (/healthz + catch-all 404)
├── sites/       # project *.conf files (read-only mount)
├── ssl/         # local certs (never committed)
└── scripts/     # common.sh, build.sh, inspect.sh, test.sh
```

---

<div dir="rtl" align="right">

# فارسی

در DockerLab، Apache یک وب‌سرور و FastCGI Proxy **کاملاً مستقل و بدون PHP** مبتنی بر `httpd:2.4.72-alpine` است.

> **نکته `v2.0.0`:** قالب‌های `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) روی Image رسمی و پین‌شده `httpd:*-alpine` (پیش‌فرض `httpd:2.4.72-alpine`) مانت می‌کنند؛ Image قدیمی `dockerlab/apache:stable` همچنان برای پروژه‌های قدیمی‌تر پشتیبانی می‌شود.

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

</div>
