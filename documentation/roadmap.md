# DockerLab Roadmap

[English](#english) | [فارسی](#فارسی)

---

# English

## Current Status (Completed)

1. **PHP Runtime & Feature Profiles**: Fully implemented for PHP `8.3`, `8.4`, and `8.5`, including base images, modular extension installers, standard and manifest-driven `full` profiles, SHA-256 deduplication, `STALE` detection, and project YAML resolution.
2. **Docker Safety & MCP**: Created `DOCKER_SAFETY.md` and `AGENTS.md`, redesigned `clean.sh` with dry-run default, built the read-only MCP server (`dockerlab-docker-ro`), and configured the official `dockerlab` profile in Docker MCP Toolkit.
3. **Comprehensive Documentation**: Complete documentation hierarchy under `documentation/`.
4. **Standalone Nginx** (`infrastructure/nginx/`): Completed, security/technically audited, and tested (`dockerlab/nginx:stable` without PHP, `PATH_INFO` fix, dynamic DNS IP rotation test, cleanup of legacy `wordpress:php*` images and old test volume with explicit user approval). Full docs in [nginx/README.md](./nginx/README.md).
5. **Standalone Apache** (`infrastructure/apache/`): Completed and tested (`dockerlab/apache:stable` based on `httpd:2.4.72-alpine`, no PHP/`mod_php`, full coexistence with Nginx on ports `8082`/`8444`). Full docs in [apache/README.md](./apache/README.md).

## Future Phases (Not Implemented in This Phase)

6. **Shared MariaDB & Redis** (`infrastructure/database/` and `infrastructure/redis/`)
7. **phpMyAdmin** as an optional tools service
8. **WordPress Template Rebuild** using standalone DockerLab PHP images and standalone webservers
9. **Standard Project Configuration** (finalizing the YAML contract for Compose integration)
10. **Central Project CLI** (`dev`, invoking `scripts/build-profile.sh --print-image`)
11. **Laravel Template** in a dedicated phase
12. **Real Project Migration** after full infrastructure stabilization and verified backups

---

<div dir="rtl" align="right">

# فارسی

## وضعیت فعلی (تکمیل‌شده)

1. **PHP Runtime و Feature Profiles**: پیاده‌سازی کامل برای PHP `8.3`، `8.4` و `8.5`، شامل Base Imageها، Extension Installerهای ماژولار، Profileهای استاندارد و `full` مبتنی بر Manifest، Deduplication با SHA-256، تشخیص `STALE` و Resolve از YAML پروژه.
2. **Docker Safety و MCP**: ایجاد `DOCKER_SAFETY.md` و `AGENTS.md`، بازطراحی `clean.sh` با پیش‌فرض Dry Run، ساخت سرور MCP فقط-خواندنی (`dockerlab-docker-ro`) و پروفایل رسمی `dockerlab` در Docker MCP Toolkit.
3. **مستندسازی کامل**: همین ساختار مستندات فارسی در `documentation/`.
4. **Nginx مستقل** (`infrastructure/nginx/`): تکمیل، ممیزی فنی/امنیتی و تست‌شده (`dockerlab/nginx:stable` بدون PHP، رفع باگ `PATH_INFO`، تست تغییر IP پویای DNS، پاک‌سازی Imageهای منسوخ `wordpress:php*` و Volume تستی قدیمی با تأیید صریح کاربر). مستندات کامل در [nginx/README.md](./nginx/README.md).
5. **Apache مستقل** (`infrastructure/apache/`): تکمیل و تست‌شده (`dockerlab/apache:stable` مبتنی بر `httpd:2.4.72-alpine`، بدون PHP/`mod_php`، هم‌زیستی کامل با Nginx روی پورت‌های `8082`/`8444`). مستندات کامل در [apache/README.md](./apache/README.md).

## مراحل آینده (در این فاز پیاده‌سازی نشده‌اند)

6. **MariaDB و Redis مشترک** (`infrastructure/database/` و `infrastructure/redis/`)
7. **phpMyAdmin** به‌عنوان سرویس ابزار اختیاری
8. **بازسازی WordPress Template** با PHP مستقل (Imageهای DockerLab) و Web Server مستقل
9. **Project Configuration استاندارد** (تکمیل قرارداد YAML برای اتصال به Compose)
10. **CLI مرکزی مدیریت پروژه‌ها** با دستور `dev` (با استفاده از `scripts/build-profile.sh --print-image`)
11. **افزودن Laravel Template** در مرحله مجزا
12. **انتقال پروژه‌های واقعی** پس از پایدارشدن کامل زیرساخت و گرفتن Backup کامل

</div>
