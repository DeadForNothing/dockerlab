# مستندات جامع DockerLab

این مجموعه مرجع کامل و خودبسنده برای مدیریت، توسعه، عیب‌یابی و ایمنی زیرساخت **DockerLab** است. تمام راهنماها بر اساس وضعیت واقعی پروژه در `~/DockerLab` نوشته شده‌اند.

> **قوانین ایمنی پیش از هر عملیات:** پیش از اجرای هر دستور حذف یا پاک‌سازی، حتماً [DOCKER_SAFETY.md](../DOCKER_SAFETY.md) و [AGENTS.md](../AGENTS.md) را مطالعه کنید.

---

## فهرست مستندات

### شروع و معماری کلان
- [شروع کار (Getting Started)](./getting-started.md)
- [معماری کلی DockerLab](./architecture.md)
- [مبانی کاربردی Docker](./docker-fundamentals.md)
- [راهنمای Docker Compose](./docker-compose-guide.md)
- [نقشه راه آینده (Roadmap)](./roadmap.md)
- [معماری نهایی Runtime، بایگانی پروژه و آمادگی CLI (تصمیمات قفل‌شده)](./architecture/runtime-and-cli-readiness.md)

### نقطه شروع سریع — وضعیت پایه v1 (تأییدشده)

#### Imageهای رسمی و پین‌شده
- **PHP Runtime (۳ Image واحد با Composer `2.11.4` و `XDEBUG_MODE=off`):** `dockerlab/php:8.3` (`8.3.38`)، `dockerlab/php:8.4` (`8.4.29`)، `dockerlab/php:8.5` (`8.5.14`) — شامل ۱۰ اکستنشن Core + `Zend OPcache` + `redis 6.4.0` + `imagick 3.8.1` (با پشتیبانی `WebP`) + `soap` + `xdebug 3.5.3`.
- **وب‌سرورهای مستقل (بدون PHP):** `dockerlab/nginx:stable` (`nginx/1.30.9`)، `dockerlab/apache:stable` (`Apache/2.4.72`).
- **سرویس‌های مشترک پین‌شده:** `mariadb:11.8.10` (`127.0.0.1:3306`)، `redis:7.4.12-alpine` (`127.0.0.1:6379`)، `phpmyadmin:5.2.3-apache` (`127.0.0.1:8091`, پروفایل `tools`) و `postgres:18.7-alpine` (`127.0.0.1:5432`, پروفایل اختیاری `postgres` — پیش‌فرض خاموش).
- **وضعیت `PHP 8.6`:** متوقف به‌دلیل عدم سازگاری فعلی PECL (`xdebug 3.5.3` با سقف `8.5.99` و خطای نصب `imagick-3.8.1`).

#### دستورهای امن سرویس‌های مشترک
```bash
# راه‌اندازی فقط MariaDB و Redis
docker compose -f ~/DockerLab/infrastructure/compose.yml --env-file ~/DockerLab/infrastructure/.env up -d

# راه‌اندازی همراه phpMyAdmin (http://127.0.0.1:8091)
docker compose -f ~/DockerLab/infrastructure/compose.yml --env-file ~/DockerLab/infrastructure/.env --profile tools up -d

# راه‌اندازی همراه PostgreSQL اختیاری (127.0.0.1:5432)
dev infra up --postgres   # یا با phpMyAdmin: dev infra up --tools --postgres

# خاموش‌کردن امن (مطلقاً بدون -v تا Volumeها و dockerlab-services حفظ شوند)
docker compose -f ~/DockerLab/infrastructure/compose.yml --env-file ~/DockerLab/infrastructure/.env --profile tools --profile postgres down
```

#### ساخت پروژه جدید WordPress از قالب ماژولار
```bash
cp -a ~/DockerLab/templates/wordpress ~/Projects/mysite
cd ~/Projects/mysite && cp .env.example .env
~/DockerLab/infrastructure/database/scripts/create-project-db.sh mysite_db mysite_user
# مقادیر PROJECT_NAME, COMPOSE_PROJECT_NAME, APP_PORT, DB_*, REDIS_* را در .env تنظیم کنید
docker compose up -d          # سوییچ بین nginx/apache و 8.3/8.4/8.5 فقط با تغییر .env
docker compose down           # توقف امن (بدون -v)
```
> **یادآوری WooCommerce و Cron:** پس از فعال‌سازی WooCommerce یک‌بار **Settings → Permalinks → Save Changes** را ذخیره کنید تا مسیرهای `/product/...` و `/product-category/...` ثبت شوند. برای اجرای `WP-Cron` در توسعه محلی: `docker compose exec php php /var/www/html/wp-cron.php`.

#### افزودن Extension جدید (بدون ساخت Image مجزا)
1. اکستنشن را فقط به `infrastructure/php/manifests/extensions.json` و اسکریپت installer داخل `infrastructure/php/extensions/` اضافه کنید.
2. همان تگ ثابت را بازسازی و تست کنید:
   ```bash
   ./infrastructure/php/scripts/build.sh --keep-prev 8.3 8.4 8.5
   ./infrastructure/php/scripts/verify.sh
   ```
3. پروژه‌های فعال را `recreate` کنید و پس از تأیید سلامت، تگ موقت `:prev` و dangling image را با پاک‌سازی امن حذف کنید.

---

### زیرساخت PHP Runtime (استاندارد فعلی: `dockerlab/php:8.3`, `8.4`, `8.5`)
- [Dockerfile واحد (`infrastructure/php/Dockerfile`)](../infrastructure/php/Dockerfile)
- [اسکریپت ساخت (`build.sh`)](../infrastructure/php/scripts/build.sh)
- [اسکریپت تست (`verify.sh`)](../infrastructure/php/scripts/verify.sh)
- [آرشیو فایل‌های قدیمی Profileمحور](../archive/legacy-php-profiles/README.md)
- [معماری PHP Feature Profile System (تاریخی/مرجع قبلی)](./php/php-architecture.md)
- [نسخه‌های PHP و ماتریس سازگاری](./php/php-versions.md)
- [مدیریت Extensionها و Registry](./php/php-extensions.md)
- [راهنمای Profileهای استاندارد و سفارشی (مرجع قبلی)](./php/php-profiles.md)
- [راهنمای Full Images (مرجع قبلی)](./php/php-full-images.md)
- [سیستم Build، Hash و Deduplication](./php/php-build-system.md)
- [عیب‌یابی خطاهای PHP](./php/php-troubleshooting.md)
- [خلاصه فنی و نتایج تست اولیه (انگلیسی)](./php-feature-system.md)
- [گزارش ممیزی و فهرست‌برداری کامل Imageهای PHP](./php/php-image-inventory-audit.md)

### ابزار خط فرمان چنداستکه (`dev` CLI — MVP v1)
- [راهنمای کامل `dev` CLI و ساخت Adapter جدید (`laravel`, `inertia-react`, `python`)](./cli/README.md)

### قالب‌های پروژه
- [قالب ماژولار WordPress (`templates/wordpress/`) — تست‌شده با WP 7.2 و WooCommerce 11.4.1](../templates/wordpress/README.md)
- [قالب ماژولار Laravel (`templates/laravel/`) — همراه پروفایل‌های اختیاری `vite` (Node 24 LTS)، `queue` و `scheduler`](../templates/laravel/README.md)
- [قالب ماژولار Python (`templates/python/`) — FastAPI/Django/Worker روی `python:3.13.18-slim-bookworm` + `./src/.venv`](../templates/python/README.md)
- [قالب ماژولار Node.js (`templates/node/`) — Express/Fastify/Nest/Next/Nuxt/Vite روی `node:24.24.0-alpine`](../templates/node/README.md)
- [قالب ماژولار Go (`templates/go/`) — تست‌شده زنده روی `golang:1.27.5-alpine` با `--db postgres` و کش مشترک `1000:1000`](../templates/go/README.md)
- [قالب ماژولار Rust (`templates/rust/`) — تست‌شده زنده روی `rust:1.100.1-bookworm` با `--db mariadb`، کش مشترک `cargo` و `clean-target`](../templates/rust/README.md)

### سرویس‌های مشترک (`dockerlab-infra` روی شبکه `dockerlab-services`)
- [فایل Compose سرویس‌های مشترک (`compose.yml`)](../infrastructure/compose.yml)
- [مانیفست نسخه‌ها و پورت‌ها (`services.json`)](../infrastructure/services.json)
- [اسکریپت ساخت DB و User مجزا برای MariaDB (`create-project-db.sh`)](../infrastructure/database/scripts/create-project-db.sh)
- [اسکریپت ساخت DB و Role مجزا برای PostgreSQL (`create-project-pg-db.sh`)](../infrastructure/database/scripts/create-project-pg-db.sh)
- [پروفایل‌های `local-db` ایزوله (`infrastructure/db-profiles/`)](../infrastructure/db-profiles/local-mariadb.yml)
- [راهنمای آپگرید و Rollback سرویس‌های مشترک دیتابیس (MariaDB و PostgreSQL)](./operations/database-upgrade-guide.md)

### زیرساخت Nginx مستقل (Phase 2)
- [مستندات کامل Nginx مستقل](./nginx/README.md)
- [معماری Nginx](./nginx/architecture.md)
- [اتصال به PHP-FPM](./nginx/php-fpm-integration.md)
- [نتایج تست واقعی Nginx](./nginx/testing.md)

### زیرساخت Apache مستقل (Phase 3)
- [مستندات کامل Apache مستقل](./apache/README.md)
- [معماری Apache](./apache/architecture.md)
- [اتصال به PHP-FPM](./apache/php-fpm-integration.md)
- [هم‌زیستی Apache و Nginx](./apache/nginx-coexistence.md)
- [نتایج تست واقعی Apache](./apache/testing.md)

### Imageها و Containerها
- [مدیریت Imageها](./images/image-management.md)
- [قوانین Tagging و Metadata](./images/image-tags.md)
- [پاک‌سازی امن Imageها](./images/image-cleanup.md)
- [مدیریت Containerها](./containers/container-management.md)
- [مشاهده Logs و Debugging](./containers/logs-and-debugging.md)
- [پایش منابع (RAM و CPU)](./containers/resource-monitoring.md)

### ذخیره‌سازی و شبکه
- [مدیریت Volumeها](./storage/volumes.md)
- [Bind Mountها](./storage/bind-mounts.md)
- [Backup و Restore](./storage/backups.md)
- [ایمنی داده‌ها](./storage/data-safety.md)
- [شبکه‌های Docker](./networking/networks.md)
- [Portها و دسترسی localhost](./networking/ports-and-access.md)

### اسکریپت‌ها
- [مرجع کامل اسکریپت‌ها](./scripts/scripts-reference.md)
- [اسکریپت‌های Build](./scripts/build-scripts.md)
- [اسکریپت‌های Profile و Resolve](./scripts/profile-scripts.md)
- [اسکریپت Clean و Audit](./scripts/cleanup-scripts.md)

### Docker MCP و Antigravity
- [راه‌اندازی Docker MCP](./mcp/docker-mcp-setup.md)
- [اتصال به Antigravity](./mcp/antigravity-integration.md)
- [سطوح دسترسی و محدودیت‌های فنی](./mcp/permissions.md)
- [سیاست ایمنی MCP](./mcp/safety-policy.md)

### عیب‌یابی
- [خطاهای رایج Docker](./troubleshooting/common-errors.md)
- [مشکلات شبکه](./troubleshooting/networking.md)
- [خطاهای Build](./troubleshooting/build-errors.md)
- [مشکلات WSL2 و Docker Desktop](./troubleshooting/wsl-docker-desktop.md)
