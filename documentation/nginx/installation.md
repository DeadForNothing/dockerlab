# Building, Installing & Running Nginx

[English](#english) | [فارسی](#فارسی)

---

# English

> **v2.0.0 note:** `v2.0.0` project templates mount base configs read-only (`:ro`) directly onto official pinned `nginx:*-alpine` images (default `nginx:1.30.9-alpine`) — no custom build step is needed. Building `dockerlab/nginx:stable` remains supported for legacy standalone setups.

## Prerequisites

- Active Docker Engine / Desktop (verified: `29.10.2`)
- Docker Compose (verified: `v5.8.1`)
- PHP runtime images (when connecting to PHP-FPM)

## 1. Build Image (Legacy Standalone)

```bash
cd ~/DockerLab/infrastructure/nginx
./scripts/build.sh
```

This builds `dockerlab/nginx:stable` from `nginx:1.30.9-alpine` and records the config hash in a label. Subsequent runs reuse the image when unchanged.

## 2. Create Shared Network (One-Time)

```bash
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy
```

Because `docker-compose.yml` declares this network as `external: true`, running `docker compose down` does not delete it.

## 3. Configure Ports (If Needed)

In the current WSL environment audit, ports `80` and `8080` were occupied, so conflict-free defaults in `docker-compose.yml` are:
- HTTP: `127.0.0.1:8088`
- HTTPS: `127.0.0.1:8443`

To change ports (for example, once `80`/`443` are free):

```bash
cp .env.example .env
# Edit NGINX_HTTP_PORT and NGINX_HTTPS_PORT
```

## 4. Start & Stop

```bash
docker compose up -d
docker compose ps
docker compose logs --tail 50

# Safe stop (keeps network and data)
docker compose stop
docker compose down
```

---

<div dir="rtl" align="right">

# فارسی

> **نکته `v2.0.0`:** قالب‌های `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) مستقیماً روی Image رسمی و پین‌شده `nginx:*-alpine` (پیش‌فرض `nginx:1.30.9-alpine`) مانت می‌کنند و نیازی به Build اختصاصی ندارند. ساخت `dockerlab/nginx:stable` همچنان برای پروژه‌ها و استقرارهای مستقل legacy پشتیبانی می‌شود.

## پیش‌نیازها

- Docker Engine / Desktop فعال (بررسی‌شده: `29.10.2`)
- Docker Compose (بررسی‌شده: `v5.8.1`)
- Imageهای PHP فاز قبل (در صورت اتصال به PHP-FPM)

## 1. ساخت Image (نسخه مستقل legacy)

```bash
cd ~/DockerLab/infrastructure/nginx
./scripts/build.sh
```

این اسکریپت `dockerlab/nginx:stable` را از `nginx:1.30.9-alpine` می‌سازد و Hash پیکربندی را در Label ذخیره می‌کند. در اجرای بعدی اگر تغییری نباشد، همان Image را Reuse می‌کند.

## 2. ایجاد شبکه مشترک (فقط یک‌بار)

```bash
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy
```

چون این شبکه در `docker-compose.yml` به‌صورت `external: true` تعریف شده، اجرای `docker compose down` روی Nginx آن را حذف نمی‌کند.

## 3. تنظیم پورت‌ها (در صورت نیاز)

در ممیزی محیط فعلی WSL، پورت‌های `80` و `8080` اشغال بودند؛ به همین دلیل پورت‌های پیش‌فرض بدون تداخل در `docker-compose.yml` عبارتند از:
- HTTP: `127.0.0.1:8088`
- HTTPS: `127.0.0.1:8443`

برای تغییر پورت (مثلاً وقتی `80`/`443` آزاد شدند):

```bash
cp .env.example .env
# ویرایش NGINX_HTTP_PORT و NGINX_HTTPS_PORT
```

## 4. اجرا و توقف

```bash
docker compose up -d
docker compose ps
docker compose logs --tail 50

# توقف ایمن (بدون حذف شبکه یا داده)
docker compose stop
docker compose down
```

</div>
