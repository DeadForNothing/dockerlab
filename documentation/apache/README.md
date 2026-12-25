# مستندات زیرساخت مستقل Apache در DockerLab

این مجموعه مرجع کامل معماری، ساخت، اتصال به PHP-FPM، هم‌زیستی با Nginx، امنیت، SSL محلی و عیب‌یابی **Apache مستقل (`dockerlab/apache:stable`)** در پروژه DockerLab است.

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
