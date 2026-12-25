# Apache Management Scripts Reference

[English](#english) | [فارسی](#فارسی)

---

# English

Path: `~/DockerLab/infrastructure/apache/scripts/`

> **v2.0.0 note:** `build.sh` builds the legacy `dockerlab/apache:stable` image for older projects; `v2.0.0` templates mount base configs read-only (`:ro`) directly onto official pinned `httpd:*-alpine` images.

| Script | Purpose | Type |
| --- | --- | --- |
| `common.sh` | Shared helpers, reads `manifests/apache.json`, computes SHA-256 across all config files | Library |
| `build.sh` | Builds or reuses legacy `dockerlab/apache:stable` (`--force`, `--no-cache`, `--print-image`) | Build |
| `inspect.sh` | Prints metadata, hash, verifies no PHP, runs `httpd -v/-t/-S/-M` (`--verbose` adds `httpd -V`) | Read-only |
| `test.sh` | Runs all 18 real container tests including Nginx coexistence and cleans up only temporary test resources | Test |

---

<div dir="rtl" align="right">

# فارسی

مسیر: `~/DockerLab/infrastructure/apache/scripts/`

> **نکته `v2.0.0`:** اسکریپت `build.sh` Image قدیمی `dockerlab/apache:stable` را برای پروژه‌های legacy می‌سازد؛ قالب‌های `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) مستقیماً روی Image رسمی و پین‌شده `httpd:*-alpine` مانت می‌کنند.

| اسکریپت | کاربرد | نوع |
| --- | --- | --- |
| `common.sh` | توابع مشترک، خواندن `manifests/apache.json` و محاسبه SHA-256 کل تنظیمات | کتابخانه |
| `build.sh` | ساخت یا استفاده مجدد از `dockerlab/apache:stable` (`--force`، `--no-cache`، `--print-image`) | Build |
| `inspect.sh` | نمایش Metadata، Hash، نبود PHP، `httpd -v/-t/-S/-M` (و `--verbose` برای `httpd -V`) | Read-only |
| `test.sh` | اجرای کامل ۱۸ تست واقعی کانتینر شامل هم‌زیستی با Nginx و پاک‌سازی خودکار منابع موقت تست | Test |

</div>
