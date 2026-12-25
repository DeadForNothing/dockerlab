# اسکریپت Clean و Audit (`clean.sh`)

## پیش‌فرض: Dry Run (فقط گزارش)

اجرای `./scripts/clean.sh` بدون Flag **هیچ چیزی حذف نمی‌کند** و گزارش کامل شامل موارد زیر را چاپ می‌کند:
- Imageهای PHP مدیریت‌شده (`org.dockerlab.managed=true` یا `com.dockerlab.managed=true`)
- Imageهای منقضی (`STALE`) — با بررسی Profileهای نام‌دار **و** ترکیب‌های پویای Extension
- منابع مشترک (`[SHARED]`)
- Containerهای متوقف و در حال اجرا متعلق به DockerLab
- Volumeهای DockerLab و Volumeهای خارجی/Compose (همگی **محافظت‌شده**)
- Networkهای DockerLab (**محافظت‌شده**)
- خلاصه Build Cache (فقط گزارش)
- حجم فضای قابل آزادسازی در Scope انتخاب‌شده

## Syntax و گزینه‌ها

```bash
./scripts/clean.sh                     # Dry Run کامل (پیش‌فرض)
./scripts/clean.sh --stale             # Dry Run فقط Imageهای STALE
./scripts/clean.sh --images            # Dry Run تمام Imageهای PHP بدون Container
./scripts/clean.sh --json              # خروجی JSON فقط-خواندنی
./scripts/clean.sh --stale --execute   # حذف تعاملی فقط Imageهای STALE
./scripts/clean.sh --images --execute  # حذف تعاملی فقط Imageهای PHP بدون Container
```

## قوانین ایمنی

- `--execute` بدون تعیین صریح `--stale` یا `--images` **رد می‌شود**.
- `--json` با `--execute` **رد می‌شود**.
- Volumeها، دیتابیس‌ها، Networkها و منابع غیر DockerLab **هرگز** حذف نمی‌شوند.
- قبل از حذف هر Image، تمام Containerهای فعال و متوقف (`docker ps -a`) بررسی می‌شوند.
