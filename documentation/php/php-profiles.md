# Standard & Custom PHP Profiles Guide

[English](#english) | [فارسی](#فارسی)

---

# English

## Standard Profiles

| Profile | Extensions | Best For | Not Suitable For | Base |
| --- | --- | --- | --- | --- |
| `base` | 10 core + Composer only | Lightweight scripts and simple microservices | Projects requiring Redis or Imagick | `<ver>-base` |
| `wordpress` | `imagick` | Standard WordPress | Projects requiring Redis object cache | `<ver>-base` |
| `redis` | `redis` | APIs or Laravel projects needing Redis | WordPress requiring Imagick | `<ver>-base` |
| `imagick` | `imagick` | Image processing projects (same image ID as `wordpress`) | Projects requiring Redis | `<ver>-base` |
| `development` | `redis`, `imagick`, `xdebug` | Daily development with debugging | **Production** (includes Xdebug) | `<ver>-base` |
| `full` | Auto from manifest (`auto (all supported)`) | Full development and compatibility testing | **Production** (includes Xdebug) | `<ver>-base` |

## Build Examples

```bash
cd ~/DockerLab/infrastructure/php
./scripts/build-profile.sh 8.5 redis
./scripts/build-profile.sh 8.5 imagick
./scripts/build-profile.sh 8.5 redis imagick
./scripts/build-profile.sh 8.5 imagick redis   # Reuses the exact same image!
./scripts/build-profile.sh 8.5 development
./scripts/build-profile.sh 8.5 full
```

## Creating a Custom Profile

Create a JSON file under `infrastructure/php/profiles/`, for example `woocommerce.json`:

```json
{
  "name": "woocommerce",
  "description": "WooCommerce runtime with Redis and Imagick",
  "extensions": ["redis", "imagick"]
}
```

Then build it:

```bash
./scripts/build-profile.sh 8.3 woocommerce
```

If its extension set matches an existing image (such as `8.3-imagick-redis`), no duplicate build occurs; the new tag `dockerlab/php:8.3-woocommerce` simply points to the same image ID.

---

<div dir="rtl" align="right">

# فارسی

## Profileهای استاندارد

| Profile | Extensionها | مناسب برای | نامناسب برای | Base |
| --- | --- | --- | --- | --- |
| `base` | فقط 10 Core + Composer | اسکریپت‌های سبک و میکروسرویس‌های ساده | پروژه‌های نیازمند Redis یا Imagick | `<ver>-base` |
| `wordpress` | `imagick` | وردپرس استاندارد | پروژه‌های نیازمند Object Cache با Redis | `<ver>-base` |
| `redis` | `redis` | API یا Laravel نیازمند Redis | وردپرس نیازمند Imagick | `<ver>-base` |
| `imagick` | `imagick` | پروژه‌های پردازش تصویر (هم‌ID با `wordpress`) | پروژه‌های نیازمند Redis | `<ver>-base` |
| `development` | `redis`, `imagick`, `xdebug` | توسعه روزمره با Debug | **Production** (دارای Xdebug) | `<ver>-base` |
| `full` | خودکار از Manifest (`auto (all supported)`) | توسعه کامل و تست سازگاری | **Production** (دارای Xdebug) | `<ver>-base` |

## مثال‌های ساخت

```bash
cd ~/DockerLab/infrastructure/php
./scripts/build-profile.sh 8.5 redis
./scripts/build-profile.sh 8.5 imagick
./scripts/build-profile.sh 8.5 redis imagick
./scripts/build-profile.sh 8.5 imagick redis   # دقیقاً همان Image قبلی Reuse می‌شود!
./scripts/build-profile.sh 8.5 development
./scripts/build-profile.sh 8.5 full
```

## ساخت Profile سفارشی

یک فایل JSON در `infrastructure/php/profiles/` بسازید، مثلاً `woocommerce.json`:

```json
{
  "name": "woocommerce",
  "description": "WooCommerce runtime with Redis and Imagick",
  "extensions": ["redis", "imagick"]
}
```

سپس اجرا کنید:

```bash
./scripts/build-profile.sh 8.3 woocommerce
```

اگر ترکیب Extension آن با یک Image موجود (مثل `8.3-imagick-redis`) یکی باشد، هیچ Build تکراری انجام نمی‌شود و همان Image ID با Tag جدید `dockerlab/php:8.3-woocommerce` قابل استفاده خواهد بود.

</div>
