# Building, Installing & Running Apache

[English](#english) | [فارسی](#فارسی)

---

# English

> **v2.0.0 note:** `v2.0.0` project templates mount base configs read-only (`:ro`) directly onto official pinned `httpd:*-alpine` images (default `httpd:2.4.72-alpine`) — no custom build step is needed. Building `dockerlab/apache:stable` remains supported for legacy standalone setups.

## Build Image (Legacy Standalone)

```bash
cd ~/DockerLab/infrastructure/apache
./scripts/build.sh
```

## Create Shared Network (If Missing)

```bash
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy
```

## Run & Manage

Default conflict-free ports: `127.0.0.1:8082` (HTTP) and `127.0.0.1:8444` (HTTPS). To customize, copy `.env.example` to `.env`.

```bash
docker compose up -d
docker compose ps
docker compose logs --tail 50

# Zero-downtime reload after editing sites/*.conf
docker exec dockerlab-apache httpd -t && docker exec dockerlab-apache httpd -k graceful

# Safe stop (keeps external network)
docker compose down
```

---

<div dir="rtl" align="right">

# فارسی

> **نکته `v2.0.0`:** قالب‌های `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) مستقیماً روی Image رسمی و پین‌شده `httpd:*-alpine` (پیش‌فرض `httpd:2.4.72-alpine`) مانت می‌کنند و نیازی به Build اختصاصی ندارند. ساخت `dockerlab/apache:stable` همچنان برای پروژه‌ها و استقرارهای مستقل legacy پشتیبانی می‌شود.

## ساخت Image (نسخه مستقل legacy)

```bash
cd ~/DockerLab/infrastructure/apache
./scripts/build.sh
```

## ایجاد شبکه مشترک (در صورت نبود)

```bash
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy
```

## اجرا و مدیریت

پورت‌های پیش‌فرض بدون تداخل: `127.0.0.1:8082` (HTTP) و `127.0.0.1:8444` (HTTPS). برای تغییر، `.env.example` را به `.env` کپی کنید.

```bash
docker compose up -d
docker compose ps
docker compose logs --tail 50

# Reload بدون قطعی پس از ویرایش sites/*.conf
docker exec dockerlab-apache httpd -t && docker exec dockerlab-apache httpd -k graceful

# توقف ایمن (بدون حذف شبکه external)
docker compose down
```

</div>
