# مستندات زیرساخت مستقل Nginx در DockerLab

این مجموعه مرجع کامل معماری، ساخت، اتصال به PHP-FPM، مدیریت چند پروژه، امنیت، HTTPS محلی و عیب‌یابی **Nginx مستقل (`dockerlab/nginx:stable`)** در پروژه DockerLab است.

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
