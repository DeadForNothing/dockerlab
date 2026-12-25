> **Archived / Historical Document | سند تاریخی بایگانی‌شده:**
> These files are kept for historical reference only and are **not used** by DockerLab `v2.0.0`.
> این فایل‌ها صرفاً برای حفظ تاریخچه نگهداری می‌شوند و در معماری فعال `v2.0.0` استفاده نمی‌شوند.

# آرشیو فایل‌های قدیمی سیستم Profileمحور PHP

این پوشه صرفاً برای حفظ تاریخچه نگهداری می‌شود و **هیچ‌یک از فایل‌های آن در معماری فعال DockerLab استفاده نمی‌شوند.**

## معماری فعال فعلی
- **Dockerfile واحد:** `infrastructure/php/Dockerfile`
- **اسکریپت ساخت:** `infrastructure/php/scripts/build.sh`
- **اسکریپت تست:** `infrastructure/php/scripts/verify.sh`
- **۳ Image رسمی:** `dockerlab/php:8.3`، `dockerlab/php:8.4` و `dockerlab/php:8.5` (همراه تمام اکستنشن‌های Core + `redis`, `imagick`, `soap`, `xdebug` با `XDEBUG_MODE=off` و Composer)

## فایل‌های منتقل‌شده به اینجا
- `Dockerfile` (نسخه قدیمی `base`-only)
- `examples/project-config.example.yaml`
- `scripts/build-base.sh`
- `scripts/build-profile.sh`
- `scripts/build-all.sh`
- `scripts/build-all-profiles.sh`
- `scripts/list-profiles.sh`

> **یادداشت:** سه مورد `Dockerfile.profile`، `profiles/` و `scripts/resolve-profile.sh` فعلاً در `infrastructure/php/` حفظ شده‌اند، زیرا اسکریپت‌های `common.sh` و `clean.sh` هنوز به آن‌ها ارجاع دارند (`Dockerfile.profile` و `profiles/` در `.dockerignore` از Docker Build Context خارج شده‌اند).
