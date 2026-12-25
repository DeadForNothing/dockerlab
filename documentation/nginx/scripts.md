# Nginx Management Scripts Reference

[English](#english) | [فارسی](#فارسی)

---

# English

Path: `~/DockerLab/infrastructure/nginx/scripts/`

> **v2.0.0 note:** `build.sh` builds the legacy `dockerlab/nginx:stable` image for older projects; `v2.0.0` templates mount base configs read-only (`:ro`) directly onto official pinned `nginx:*-alpine` images.

| Script | Purpose | Type |
| --- | --- | --- |
| `common.sh` | Shared helpers, reads `manifests/nginx.json`, computes SHA-256 across all config files | Library |
| `build.sh` | Builds or reuses legacy `dockerlab/nginx:stable` (`--force`, `--no-cache`, `--print-image`) | Build |
| `inspect.sh` | Shows version, size, labels, hash comparison, no-PHP check, `nginx -t` (`--full-config` runs `nginx -T`), and related containers | Read-only |
| `test.sh` | Runs all 10 real container tests with automatic cleanup of only its temporary resources (`dlab-nginx-test-*`) | Test |

## Examples

```bash
cd ~/DockerLab/infrastructure/nginx
./scripts/build.sh
./scripts/inspect.sh
./scripts/inspect.sh --full-config
./scripts/test.sh
```

---

<div dir="rtl" align="right">

# فارسی

مسیر: `~/DockerLab/infrastructure/nginx/scripts/`

> **نکته `v2.0.0`:** اسکریپت `build.sh` Image قدیمی `dockerlab/nginx:stable` را برای پروژه‌های legacy می‌سازد؛ قالب‌های `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) مستقیماً روی Image رسمی و پین‌شده `nginx:*-alpine` مانت می‌کنند.

| اسکریپت | کاربرد | نوع |
| --- | --- | --- |
| `common.sh` | توابع مشترک، خواندن `manifests/nginx.json`، محاسبه SHA-256 کل تنظیمات | کتابخانه |
| `build.sh` | ساخت یا استفاده مجدد از `dockerlab/nginx:stable` (با `--force`، `--no-cache`، `--print-image`) | Build |
| `inspect.sh` | نمایش نسخه، حجم، Labelها، مقایسه Hash، تست نبود PHP، `nginx -t` (و با `--full-config` اجرای `nginx -T`) و کانتینرهای مرتبط | Read-only |
| `test.sh` | اجرای کامل ۱۰ تست واقعی کانتینر با پاک‌سازی خودکار فقط منابع موقت همین تست (`dlab-nginx-test-*`) | Test |

## نمونه‌ها

```bash
cd ~/DockerLab/infrastructure/nginx
./scripts/build.sh
./scripts/inspect.sh
./scripts/inspect.sh --full-config
./scripts/test.sh
```

</div>
