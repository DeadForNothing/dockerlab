# Docker Fundamentals (with DockerLab Examples)

[English](#english) | [فارسی](#فارسی)

---

# English

## Core Concepts

- **Image:** Read-only template containing the OS, PHP, extensions, and Composer. Example: `dockerlab/php:8.5-base` or `dockerlab/php:8.5-full`.
- **Container:** A running (or stopped) instance of an image. Deleting a container leaves the image intact.
- **Volume:** Persistent storage managed by Docker (for example `wp-lab_db_data`, which keeps database data even after container removal).
- **Bind Mount:** Direct mount of a host (WSL) directory or file into a container. Example: mounting `config/development.ini` to `/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro`.
- **Network:** Virtual network allowing containers to communicate by service name (for example `db:3306`).
- **Dockerfile:** Build recipe for an image. DockerLab uses two: `Dockerfile` (for base images) and `Dockerfile.profile` (for profile images).
- **Docker Compose:** Tool for defining and running multi-service stacks via `docker-compose.yml` (such as `templates/wordpress/docker-compose.yml`).
- **Registry:** Repository for storing and pulling images (such as Docker Hub for `php:8.4-fpm-bookworm` and `composer:2.11`).
- **Layer & Build Cache:** Each `RUN`/`COPY` instruction creates a layer. Docker caches unchanged layers to speed up subsequent builds.

## Container Lifecycle Commands

| Command | Action | Effect on Data / Volumes |
| --- | --- | --- |
| `docker stop` | Stops the container (does not remove it) | Everything preserved |
| `docker start` | Starts a stopped container again | Everything preserved |
| `docker restart` | Stops and immediately restarts the container | Everything preserved |
| `docker rm` | Removes the container itself | Named volumes preserved (unless `-v` is passed!) |
| `docker compose down` | Removes project containers and networks | **Named volumes preserved** |
| `docker compose down -v` | Removes containers, networks, **and volumes** | **Dangerous: deletes all databases and data!** |

## Image vs. Container

In DockerLab, a single image such as `dockerlab/php:8.5-redis` can simultaneously back 10 containers (for 10 different projects). Removing one container has no effect on the image or the other 9 containers.

## PHP-FPM & PHP-CLI in DockerLab

No separate CLI image is needed:

```bash
# PHP-FPM (default image mode)
docker run --rm dockerlab/php:8.5-redis

# PHP-CLI (same image with overridden entrypoint)
docker run --rm --entrypoint php dockerlab/php:8.5-redis -v
```

---

<div dir="rtl" align="right">

# فارسی

## مفاهیم اصلی

- **Image (تصویر):** قالب فقط-خواندنی شامل سیستم‌عامل، PHP، Extensionها و Composer. مثال: `dockerlab/php:8.5-base` یا `dockerlab/php:8.5-full`.
- **Container (کانتینر):** یک نمونه در حال اجرا (یا متوقف‌شده) از یک Image. اگر Container را حذف کنید، Image همچنان باقی می‌ماند.
- **Volume:** فضای ذخیره‌سازی پایدار که توسط Docker مدیریت می‌شود (مثل `wp-lab_db_data` که داده دیتابیس را حتی پس از حذف Container حفظ می‌کند).
- **Bind Mount:** اتصال مستقیم یک پوشه از هاست (WSL) به داخل Container. مثال: مانت‌کردن `config/development.ini` روی `/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro`.
- **Network:** شبکه مجازی که اجازه می‌دهد کانتینرها با نام سرویس (مثلاً `db:3306`) با هم ارتباط بگیرند.
- **Dockerfile:** دستورالعمل ساخت Image. در DockerLab دو فایل داریم: `Dockerfile` (برای Base) و `Dockerfile.profile` (برای Profileها).
- **Docker Compose:** ابزار تعریف و مدیریت همزمان چند سرویس در فایل `docker-compose.yml` (مثل `templates/wordpress/docker-compose.yml`).
- **Registry:** مخزن نگهداری و دریافت Imageها (مثل Docker Hub برای `php:8.4-fpm-bookworm` و `composer:2.11`).
- **Layer و Build Cache:** هر دستور `RUN`/`COPY` یک لایه می‌سازد. Docker لایه‌های تغییرنکرده را کش می‌کند تا Buildهای بعدی سریع شوند.

## تفاوت دستورات چرخه حیات Container

| دستور | چه کاری می‌کند؟ | اثر روی داده‌ها / Volume |
| --- | --- | --- |
| `docker stop` | کانتینر را متوقف می‌کند (حذف نمی‌کند) | همه چیز حفظ می‌شود |
| `docker start` | کانتینر متوقف‌شده را دوباره روشن می‌کند | همه چیز حفظ می‌شود |
| `docker restart` | سرویس را متوقف و بلافاصله روشن می‌کند | همه چیز حفظ می‌شود |
| `docker rm` | خود Container را حذف می‌کند | Volumeهای نام‌دار حفظ می‌شوند (مگر `-v` بزنید!) |
| `docker compose down` | Containerها و Network پروژه را حذف می‌کند | **Volumeهای نام‌دار حفظ می‌شوند** |
| `docker compose down -v` | Containerها، Network **و Volumeها** را حذف می‌کند | **خطرناک: تمام دیتابیس و داده‌ها پاک می‌شوند!** |

## تفاوت Image و Container

در DockerLab یک Image واحد مثل `dockerlab/php:8.5-redis` می‌تواند همزمان توسط ۱۰ Container (برای ۱۰ پروژه مختلف) استفاده شود. حذف یکی از Containerها هیچ اثری روی Image یا ۹ Container دیگر ندارد.

## رابطه PHP-FPM و PHP-CLI در DockerLab

نیازی به ساخت Image جداگانه برای CLI نیست:

```bash
# PHP-FPM (حالت پیش‌فرض Image)
docker run --rm dockerlab/php:8.5-redis

# PHP-CLI (از همان Image با تغییر entrypoint)
docker run --rm --entrypoint php dockerlab/php:8.5-redis -v
```

</div>
