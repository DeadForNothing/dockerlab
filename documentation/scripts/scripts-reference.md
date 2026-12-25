# DockerLab PHP Scripts Reference

[English](#english) | [فارسی](#فارسی)

---

# English

All scripts live in `~/DockerLab/infrastructure/php/scripts/` and depend only on `bash`, `docker`, and `python3`.

| Script | Purpose | Category |
| --- | --- | --- |
| `common.sh` | Shared helpers, logging, validation, YAML/JSON parser, and hash calculation | Internal library |
| `build-base.sh` | Build or reuse a single base image | Build |
| `build-all.sh` | Build all base images (and all profiles with `--with-profiles`) | Build |
| `build-profile.sh` | Dynamic, deduplicating builder for profiles and extension combinations | Build / Profile |
| `build-all-profiles.sh` | Build all standard profiles for all or selected PHP versions | Build / Profile |
| `resolve-profile.sh` | Resolve PHP version/extensions/profile/YAML to tags and cache status | Read-only |
| `list-profiles.sh` | List profiles and their cache status on `8.3/8.4/8.5` | Read-only |
| `list-extensions.sh` | List Core, Optional, and Development extensions | Read-only |
| `inspect-image.sh` | Inspect labels, hash, PHP, Composer, extensions, and `php-fpm -tt` | Read-only |
| `clean.sh` | Dry-run report (default) and safe deletion of managed PHP images only | Audit / Cleanup |

Details by group:
- [Build Scripts](./build-scripts.md)
- [Profile & Resolve Scripts](./profile-scripts.md)
- [Cleanup & Audit Script](./cleanup-scripts.md)

---

<div dir="rtl" align="right">

# فارسی

تمام اسکریپت‌ها در مسیر `~/DockerLab/infrastructure/php/scripts/` قرار دارند و فقط به `bash`، `docker` و `python3` وابسته‌اند.

| اسکریپت | کاربرد | دسته‌بندی |
| --- | --- | --- |
| `common.sh` | توابع مشترک، لاگ، Validation، پارسر YAML/JSON و محاسبه Hash | کتابخانه داخلی |
| `build-base.sh` | ساخت یا استفاده مجدد از یک Base Image | Build |
| `build-all.sh` | ساخت تمام Base Imageها (و با `--with-profiles` تمام Profileها) | Build |
| `build-profile.sh` | Builder پویا و Deduplicating برای Profileها و ترکیب‌های Extension | Build / Profile |
| `build-all-profiles.sh` | ساخت تمام Profileهای استاندارد برای تمام یا برخی نسخه‌های PHP | Build / Profile |
| `resolve-profile.sh` | Resolve کردن نسخه PHP/Extension/Profile/YAML به Tag و وضعیت | Read-only |
| `list-profiles.sh` | لیست Profileها و وضعیت کش آن‌ها روی `8.3/8.4/8.5` | Read-only |
| `list-extensions.sh` | لیست Extensionهای Core، Optional و Development | Read-only |
| `inspect-image.sh` | بررسی Label، Hash، PHP، Composer، Extensionها و `php-fpm -tt` | Read-only |
| `clean.sh` | گزارش Dry Run (پیش‌فرض) و حذف امن فقط Imageهای PHP مدیریت‌شده | Audit / Cleanup |

جزییات هر گروه:
- [اسکریپت‌های Build](./build-scripts.md)
- [اسکریپت‌های Profile و Resolve](./profile-scripts.md)
- [اسکریپت Clean و Audit](./cleanup-scripts.md)

</div>
