# Standalone Nginx Infrastructure Documentation

[English](#english) | [فارسی](#فارسی)

---

# English

Complete reference for standalone **Nginx** in **DockerLab**: architecture, configuration, PHP-FPM integration, multi-project hosting, security, local HTTPS, and troubleshooting.

> **v2.0.0 image model:** Project templates mount base configs read-only (`:ro`) onto pinned official `nginx:*-alpine` images (default `nginx:1.30.9-alpine`), while legacy `dockerlab/nginx:stable` images remain supported for older projects.

## Guides

- [Standalone Nginx Architecture](./architecture.md)
- [Build, Installation & Running](./installation.md)
- [Dockerfile & Manifest Review](./dockerfile.md)
- [Configuration & Snippets](./configuration.md)
- [PHP-FPM Integration (8.3, 8.4 & 8.5)](./php-fpm-integration.md)
- [Creating Virtual Hosts (PHP, Static, Reverse Proxy)](./virtual-hosts.md)
- [Multi-Project Setup](./multi-project.md)
- [Networking & Project Isolation](./networking.md)
- [Local Domains](./local-domains.md)
- [Local HTTPS (SSL & mkcert)](./ssl-local.md)
- [Nginx Security](./security.md)
- [Healthcheck & Monitoring](./healthcheck.md)
- [Management Scripts Reference](./scripts.md)
- [Real Test Scenarios & Results](./testing.md)
- [Troubleshooting Common Errors](./troubleshooting.md)

> Docker safety rules in [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) and [AGENTS.md](../../AGENTS.md) always take precedence over all operations.

---

<div dir="rtl" align="right">

# فارسی

این مجموعه مرجع کامل معماری، ساخت، اتصال به PHP-FPM، مدیریت چند پروژه، امنیت، HTTPS محلی و عیب‌یابی **Nginx مستقل** در پروژه DockerLab است.

> **مدل Image در `v2.0.0`:** قالب‌های پروژه (Templates) در `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) روی Image رسمی و پین‌شده `nginx:*-alpine` (پیش‌فرض `nginx:1.30.9-alpine`) مانت می‌کنند؛ Image قدیمی `dockerlab/nginx:stable` نیز همچنان برای پروژه‌های legacy پشتیبانی می‌شود.

## فهرست راهنماها

- [معماری Nginx مستقل](./architecture.md)
- [ساخت، نصب و اجرا](./installation.md)
- [بررسی Dockerfile و Manifest](./dockerfile.md)
- [ساختار تنظیمات و Snippetها](./configuration.md)
- [اتصال به PHP-FPM نسخه‌های 8.3، 8.4 و 8.5](./php-fpm-integration.md)
- [ساخت Virtual Host (PHP، Static، Reverse Proxy)](./virtual-hosts.md)
- [اجرای هم‌زمان چند پروژه (Multi-Project)](./multi-project.md)
- [معماری شبکه و جداسازی پروژه‌ها](./networking.md)
- [دامنه‌های محلی (Local Domains)](./local-domains.md)
- [HTTPS محلی (SSL و mkcert)](./ssl-local.md)
- [امنیت Nginx](./security.md)
- [Healthcheck و Monitoring](./healthcheck.md)
- [مرجع اسکریپت‌های مدیریت](./scripts.md)
- [سناریوها و نتایج تست واقعی](./testing.md)
- [عیب‌یابی خطاهای رایج](./troubleshooting.md)

> قوانین ایمنی Docker در [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) و [AGENTS.md](../../AGENTS.md) همواره بر تمام عملیات مقدم هستند.

</div>
