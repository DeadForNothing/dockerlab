# Standalone Apache Infrastructure Documentation

[English](#english) | [فارسی](#فارسی)

---

# English

Complete reference for standalone **Apache** in **DockerLab**: architecture, configuration, PHP-FPM integration, Nginx coexistence, security, local SSL, and troubleshooting.

> **v2.0.0 image model:** Project templates mount base configs read-only onto pinned official `httpd:*-alpine` images (default `httpd:2.4.72-alpine`), while legacy `dockerlab/apache:stable` images remain supported for older projects.

## Guides

- [Standalone Apache Architecture](./architecture.md)
- [Build, Installation & Running](./installation.md)
- [Dockerfile & Manifest Review](./dockerfile.md)
- [Configuration, Modules & Snippets](./configuration.md)
- [PHP-FPM Integration (8.3, 8.4 & 8.5)](./php-fpm-integration.md)
- [Managing Virtual Hosts](./virtual-hosts.md)
- [Multi-Project Setup](./multi-project.md)
- [Networking & Isolation](./networking.md)
- [Apache & Nginx Coexistence](./nginx-coexistence.md)
- [Local Domains](./local-domains.md)
- [Local HTTPS (SSL & mkcert)](./ssl-local.md)
- [Apache Security](./security.md)
- [Healthcheck & Monitoring](./healthcheck.md)
- [Scripts Reference](./scripts.md)
- [Real Test Scenarios & Results](./testing.md)
- [Troubleshooting Common Errors](./troubleshooting.md)

> Docker safety rules in [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) and [AGENTS.md](../../AGENTS.md) always take precedence over all operations.

---

<div dir="rtl" align="right">

# فارسی

این مجموعه مرجع کامل معماری، ساخت، اتصال به PHP-FPM، هم‌زیستی با Nginx، امنیت، SSL محلی و عیب‌یابی **Apache مستقل** در پروژه DockerLab است.

> **مدل Image در `v2.0.0`:** قالب‌های پروژه (Templates) در `v2.0.0` تنظیمات پایه را به‌صورت read-only روی Image رسمی و پین‌شده `httpd:*-alpine` (پیش‌فرض `httpd:2.4.72-alpine`) مانت می‌کنند؛ Image قدیمی `dockerlab/apache:stable` نیز همچنان برای پروژه‌های legacy پشتیبانی می‌شود.

## فهرست راهنماها

- [معماری Apache مستقل](./architecture.md)
- [ساخت، نصب و اجرا](./installation.md)
- [بررسی Dockerfile و Manifest](./dockerfile.md)
- [ساختار تنظیمات، ماژول‌ها و Snippetها](./configuration.md)
- [اتصال به PHP-FPM نسخه‌های 8.3، 8.4 و 8.5](./php-fpm-integration.md)
- [مدیریت Virtual Hostها](./virtual-hosts.md)
- [اجرای هم‌زمان چند پروژه (Multi-Project)](./multi-project.md)
- [معماری شبکه و جداسازی](./networking.md)
- [هم‌زیستی Apache و Nginx](./nginx-coexistence.md)
- [دامنه‌های محلی (Local Domains)](./local-domains.md)
- [HTTPS محلی (SSL و mkcert)](./ssl-local.md)
- [امنیت Apache](./security.md)
- [Healthcheck و Monitoring](./healthcheck.md)
- [مرجع اسکریپت‌ها](./scripts.md)
- [سناریوها و نتایج تست واقعی](./testing.md)
- [عیب‌یابی خطاهای رایج](./troubleshooting.md)

> قوانین ایمنی Docker در [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) و [AGENTS.md](../../AGENTS.md) همواره بر تمام عملیات مقدم هستند.

</div>
