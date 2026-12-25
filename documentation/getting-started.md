# Getting Started with DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

## What is DockerLab?

DockerLab is a modular local Docker infrastructure for developing PHP projects (WordPress, Laravel, and custom applications). In the current phase, the **PHP Feature Profile System**, **safety and safe-cleanup tooling**, and **read-only MCP integration** are implemented.

## Directory Layout

```text
~/DockerLab/
├── AGENTS.md                        # Antigravity collaboration rules
├── DOCKER_SAFETY.md                 # Mandatory Docker safety reference
├── documentation/                   # This documentation suite
├── infrastructure/
│   ├── mcp/
│   │   └── dockerlab_readonly_mcp.py # Read-only MCP server
│   ├── php/                         # PHP image build & management system
│   ├── nginx/                       # (Reserved for future phase)
│   ├── apache/                      # (Reserved for future phase)
│   ├── redis/                       # (Reserved for future phase)
│   └── database/                    # (Reserved for future phase)
├── scripts/                         # (Reserved for future CLI)
└── templates/                       # Existing project templates
```

## Prerequisites

Verified versions in the current environment:
- Docker Desktop / Docker Engine: `29.10.2`
- Docker Compose: `v5.8.1`
- Docker MCP Toolkit: `v0.44.3`
- WSL2 with `Ubuntu-24.04`
- Tools inside WSL: `bash`, `docker`, `python3` (no `jq` required)
- On Windows (for the MCP server): `python` (`3.14.10`)

## Setup & Daily Commands

Run all PHP commands from inside WSL:

```bash
cd ~/DockerLab/infrastructure/php
```

```bash
# List extensions, profiles, and their local cache status
./scripts/list-extensions.sh
./scripts/list-profiles.sh

# Build or reuse all three base images (8.3, 8.4, 8.5)
./scripts/build-all.sh

# Build a custom extension combination (order-independent)
./scripts/build-profile.sh 8.5 redis imagick

# Build the Full image (full development)
./scripts/build-profile.sh 8.5 full

# Inspect an image in detail
./scripts/inspect-image.sh 8.5 full

# Safe cleanup report (dry run by default; deletes nothing)
./scripts/clean.sh
```

## Running Your First Container & Testing CLI/FPM

```bash
# Run PHP CLI
docker run --rm --entrypoint php dockerlab/php:8.5-base -v

# Run Composer
docker run --rm --entrypoint composer dockerlab/php:8.5-base --version

# Validate PHP-FPM configuration
docker run --rm --entrypoint php-fpm dockerlab/php:8.5-base -tt

# Start PHP-FPM (default CMD)
docker run -d --name php-demo dockerlab/php:8.5-base

# Inspect logs and stop/start
docker logs php-demo
docker stop php-demo
docker start php-demo
docker restart php-demo

# Remove the test container (without -v so no volume is deleted)
docker rm -f php-demo
```

## Working with WSL2 & Docker Desktop

- All project files reside inside the WSL Linux filesystem (`~/DockerLab`) to preserve I/O performance and executable permissions.
- From Windows, files can also be edited via `\\wsl.localhost\Ubuntu-24.04\home\<user>\DockerLab`.
- **Critical note:** When editing `.sh` scripts and `Dockerfile` files from Windows, keep `LF` line endings (never `CRLF`).
- If `wsl` prints a `localhost proxy configuration` warning, it typically relates to WSL NAT settings; Docker builds route through Docker Desktop's internal network.

---

<div dir="rtl" align="right">

# فارسی

## DockerLab چیست؟

DockerLab یک زیرساخت محلی و ماژولار مبتنی بر Docker برای توسعه پروژه‌های PHP (وردپرس، لاراول و اپلیکیشن‌های سفارشی) است. در فاز فعلی، **PHP Feature Profile System**، **سیستم ایمنی و پاک‌سازی امن** و **اتصال Read-only MCP** پیاده‌سازی شده‌اند.

## ساختار پوشه‌ها

```text
~/DockerLab/
├── AGENTS.md                        # قوانین همکاری Antigravity
├── DOCKER_SAFETY.md                 # مرجع اجباری ایمنی Docker
├── documentation/                   # این مجموعه مستندات
├── infrastructure/
│   ├── mcp/
│   │   └── dockerlab_readonly_mcp.py # سرور MCP فقط-خواندنی
│   ├── php/                         # سیستم کامل ساخت و مدیریت PHP Imageها
│   ├── nginx/                       # (رزرو برای فاز آینده)
│   ├── apache/                      # (رزرو برای فاز آینده)
│   ├── redis/                       # (رزرو برای فاز آینده)
│   └── database/                    # (رزرو برای فاز آینده)
├── scripts/                         # (رزرو برای CLI آینده)
└── templates/                       # قالب‌های موجود پروژه
```

## پیش‌نیازها

نسخه‌های بررسی‌شده در محیط فعلی:
- Docker Desktop / Docker Engine: `29.10.2`
- Docker Compose: `v5.8.1`
- Docker MCP Toolkit: `v0.44.3`
- WSL2 با `Ubuntu-24.04`
- ابزارهای داخل WSL: `bash`، `docker`، `python3` (بدون نیاز به `jq`)
- روی Windows (برای سرور MCP): `python` (`3.14.10`)

## راه‌اندازی و دستورات روزمره

تمام دستورات PHP از مسیر زیر در WSL اجرا می‌شوند:

```bash
cd ~/DockerLab/infrastructure/php
```

```bash
# مشاهده Extensionها و Profileها و وضعیت محلی آن‌ها
./scripts/list-extensions.sh
./scripts/list-profiles.sh

# ساخت یا استفاده مجدد از هر سه Base Image (8.3, 8.4, 8.5)
./scripts/build-all.sh

# ساخت یک Profile دلخواه (ترتیب Extensionها مهم نیست)
./scripts/build-profile.sh 8.5 redis imagick

# ساخت Full Image (توسعه کامل)
./scripts/build-profile.sh 8.5 full

# بررسی دقیق یک Image
./scripts/inspect-image.sh 8.5 full

# گزارش ایمن Clean (پیش‌فرض Dry Run است و چیزی حذف نمی‌کند)
./scripts/clean.sh
```

## اجرای اولین Container و تست CLI/FPM

```bash
# اجرای PHP CLI
docker run --rm --entrypoint php dockerlab/php:8.5-base -v

# اجرای Composer
docker run --rm --entrypoint composer dockerlab/php:8.5-base --version

# تست پیکربندی PHP-FPM
docker run --rm --entrypoint php-fpm dockerlab/php:8.5-base -tt

# اجرای PHP-FPM (CMD پیش‌فرض)
docker run -d --name php-demo dockerlab/php:8.5-base

# مشاهده لاگ‌ها و سپس توقف/روشن‌کردن
docker logs php-demo
docker stop php-demo
docker start php-demo
docker restart php-demo

# حذف کانتینر تستی (بدون -v تا هیچ Volumeای حذف نشود)
docker rm -f php-demo
```

## کار با WSL2 و Docker Desktop

- تمام فایل‌های پروژه داخل فایل‌سیستم لینوکسی WSL (`~/DockerLab`) قرار دارند تا سرعت I/O و مجوزهای اجرایی حفظ شوند.
- از ویندوز هم از طریق مسیر `\\wsl.localhost\Ubuntu-24.04\home\<user>\DockerLab` قابل ویرایش است.
- **نکته حیاتی:** هنگام ویرایش فایل‌های `.sh` و `Dockerfile` از ویندوز، خط‌پایان باید `LF` باقی بماند (نه `CRLF`).
- اگر هنگام اجرای `wsl` هشدار `localhost proxy configuration` نمایش داده شد، معمولاً مربوط به تنظیمات NAT در WSL است و Docker Build از شبکه داخلی Docker Desktop عبور می‌کند.

</div>
