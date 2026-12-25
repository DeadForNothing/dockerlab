# DockerLab Documentation Index

[English](#english) | [فارسی](#فارسی)

---

# English

Complete reference documentation for **DockerLab `v2.1.0`** — modular local Docker infrastructure and the multi-stack `dev` CLI.

> **Safety first:** Read [DOCKER_SAFETY.md](../DOCKER_SAFETY.md), [SECURITY.md](../SECURITY.md), and [AGENTS.md](../AGENTS.md) before running any cleanup or deletion command.

## Getting Started & Architecture
- [Getting Started](./getting-started.md)
- [DockerLab Architecture](./architecture.md)
- [Docker Fundamentals](./docker-fundamentals.md)
- [Docker Compose Guide](./docker-compose-guide.md)
- [Roadmap](./roadmap.md)
- [Runtime, Archiving & CLI Decisions](./architecture/runtime-and-cli-readiness.md)

## `dev` CLI & Operations (`v2.1.0`)
- [`dev` CLI Complete Reference (including `dev adopt` & `SOURCE_DIR`)](./cli/README.md)
- [Shared Database Upgrade & Rollback Guide (MariaDB & PostgreSQL)](./operations/database-upgrade-guide.md)
- [Shared Services Compose (`infrastructure/compose.yml`)](../infrastructure/compose.yml)
- [Services Manifest (`infrastructure/services.json`)](../infrastructure/services.json)
- [Image Tag Policy (`infrastructure/image-policy.json`)](../infrastructure/image-policy.json)
- [`local-db` Overlays (`local-mariadb.yml` / `local-postgres.yml`)](../infrastructure/db-profiles/local-mariadb.yml)

## Stack Templates (Live-Tested E2E)
- [WordPress Template](../templates/wordpress/README.md) · [Laravel Template](../templates/laravel/README.md) · [Python Template](../templates/python/README.md)
- [Node.js Template](../templates/node/README.md) · [Go Template](../templates/go/README.md) · [Rust Template](../templates/rust/README.md)

## PHP Runtime (`dockerlab/php:{8.3,8.4,8.5}`)
- [PHP Dockerfile](../infrastructure/php/Dockerfile) · [build.sh](../infrastructure/php/scripts/build.sh) · [verify.sh](../infrastructure/php/scripts/verify.sh)
- [PHP Architecture](./php/php-architecture.md) · [PHP Versions](./php/php-versions.md) · [PHP Extensions](./php/php-extensions.md) · [PHP Build System](./php/php-build-system.md) · [PHP Troubleshooting](./php/php-troubleshooting.md)
- [PHP Feature System Summary](./php-feature-system.md) · [PHP Inventory Audit](./php/php-image-inventory-audit.md) · [Legacy Profiles Reference](./php/php-profiles.md) · [Full Images Reference](./php/php-full-images.md)
- [Archived Legacy PHP Files](../archive/legacy-php-profiles/README.md)

## Webservers, Containers, Storage & Troubleshooting
- **Nginx:** [Nginx Index](./nginx/README.md) · [Architecture](./nginx/architecture.md) · [PHP-FPM Integration](./nginx/php-fpm-integration.md) · [Testing](./nginx/testing.md)
- **Apache:** [Apache Index](./apache/README.md) · [Architecture](./apache/architecture.md) · [PHP-FPM Integration](./apache/php-fpm-integration.md) · [Coexistence](./apache/nginx-coexistence.md) · [Testing](./apache/testing.md)
- **Images & Containers:** [Image Management](./images/image-management.md) · [Image Tags](./images/image-tags.md) · [Image Cleanup](./images/image-cleanup.md) · [Container Management](./containers/container-management.md) · [Logs & Debugging](./containers/logs-and-debugging.md) · [Resource Monitoring](./containers/resource-monitoring.md)
- **Storage & Networking:** [Volumes](./storage/volumes.md) · [Bind Mounts](./storage/bind-mounts.md) · [Backups](./storage/backups.md) · [Data Safety](./storage/data-safety.md) · [Networks](./networking/networks.md) · [Ports & Access](./networking/ports-and-access.md)
- **Scripts & MCP:** [Scripts Reference](./scripts/scripts-reference.md) · [Build Scripts](./scripts/build-scripts.md) · [Profile Scripts](./scripts/profile-scripts.md) · [Cleanup Scripts](./scripts/cleanup-scripts.md) · [Docker MCP Setup](./mcp/docker-mcp-setup.md) · [Antigravity Integration](./mcp/antigravity-integration.md) · [Permissions](./mcp/permissions.md) · [MCP Safety Policy](./mcp/safety-policy.md)
- **Troubleshooting:** [Common Errors](./troubleshooting/common-errors.md) · [Networking](./troubleshooting/networking.md) · [Build Errors](./troubleshooting/build-errors.md) · [WSL2 & Docker Desktop](./troubleshooting/wsl-docker-desktop.md)

---

<div dir="rtl" align="right">

# فارسی

فهرست جامع مستندات **DockerLab `v2.1.0`** — زیرساخت ماژولار Docker و ابزار خط فرمان چنداستکه `dev`.

> **ایمنی پیش از هر عملیات:** پیش از اجرای دستورات حذف یا پاک‌سازی، [DOCKER_SAFETY.md](../DOCKER_SAFETY.md)، [SECURITY.md](../SECURITY.md) و [AGENTS.md](../AGENTS.md) را مطالعه کنید.

## شروع سریع و معماری

- [شروع کار](./getting-started.md) · [معماری کلی](./architecture.md) · [مبانی Docker](./docker-fundamentals.md) · [راهنمای Docker Compose](./docker-compose-guide.md) · [نقشه راه](./roadmap.md)
- [معماری نهایی Runtime، بایگانی پروژه و آمادگی CLI](./architecture/runtime-and-cli-readiness.md)

## ابزار `dev` CLI و عملیات (`v2.1.0`)

- [راهنمای کامل `dev` CLI (شامل `dev adopt` و `SOURCE_DIR`)](./cli/README.md)
- [راهنمای آپگرید و Rollback سرویس‌های مشترک دیتابیس](./operations/database-upgrade-guide.md)
- [Compose سرویس‌های مشترک](../infrastructure/compose.yml) · [مانیفست نسخه‌ها](../infrastructure/services.json) · [سیاست تگ ایمیج‌ها](../infrastructure/image-policy.json) · [پروفایل‌های `local-db`](../infrastructure/db-profiles/local-mariadb.yml)

## قالب‌های پروژه

- [WordPress](../templates/wordpress/README.md) · [Laravel](../templates/laravel/README.md) · [Python](../templates/python/README.md) · [Node.js](../templates/node/README.md) · [Go](../templates/go/README.md) · [Rust](../templates/rust/README.md)

## زیرساخت PHP، وب‌سرورها و سایر اسناد

- **PHP Runtime:** [Dockerfile واحد](../infrastructure/php/Dockerfile) · [build.sh](../infrastructure/php/scripts/build.sh) · [verify.sh](../infrastructure/php/scripts/verify.sh) · [معماری PHP](./php/php-architecture.md) · [نسخه‌ها](./php/php-versions.md) · [Extensionها](./php/php-extensions.md) · [عیب‌یابی](./php/php-troubleshooting.md) · [آرشیو قدیمی](../archive/legacy-php-profiles/README.md)
- **وب‌سرورها:** [مستندات Nginx](./nginx/README.md) · [مستندات Apache](./apache/README.md)
- **مدیریت ایمیج، کانتینر، ذخیره و شبکه:** [ایمیج‌ها](./images/image-management.md) · [پاک‌سازی ایمیج‌ها](./images/image-cleanup.md) · [کانتینرها](./containers/container-management.md) · [Volumeها](./storage/volumes.md) · [بکاپ‌ها](./storage/backups.md) · [شبکه‌ها](./networking/networks.md)
- **اسکریپت‌ها، MCP و عیب‌یابی:** [مرجع اسکریپت‌ها](./scripts/scripts-reference.md) · [راه‌اندازی MCP](./mcp/docker-mcp-setup.md) · [خطاهای رایج](./troubleshooting/common-errors.md) · [WSL2 و Docker Desktop](./troubleshooting/wsl-docker-desktop.md)

</div>
