# مرجع کامل اسکریپت‌های DockerLab PHP

تمام اسکریپت‌ها در مسیر `/home/alireza/DockerLab/infrastructure/php/scripts/` قرار دارند و فقط به `bash`، `docker` و `python3` وابسته‌اند.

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
