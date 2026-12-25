# Cleanup & Audit Script (`clean.sh`)

[English](#english) | [فارسی](#فارسی)

---

# English

## Default Mode: Dry Run (Report Only)

Running `./scripts/clean.sh` without flags **deletes nothing** and prints a full audit report covering:
- Managed PHP images (`org.dockerlab.managed=true` or `com.dockerlab.managed=true`)
- Outdated (`STALE`) images — checking both named profiles **and** dynamic extension combinations
- Shared resources (`[SHARED]`)
- Stopped and running containers belonging to DockerLab
- DockerLab volumes and external/Compose volumes (all **protected**)
- DockerLab networks (**protected**)
- Build cache summary (report only)
- Reclaimable disk space in the selected scope

## Syntax & Options

```bash
./scripts/clean.sh                     # Full dry run (default)
./scripts/clean.sh --stale             # Dry run for STALE images only
./scripts/clean.sh --images            # Dry run for all unattached PHP images
./scripts/clean.sh --json              # Read-only JSON output
./scripts/clean.sh --stale --execute   # Interactive deletion of STALE images only
./scripts/clean.sh --images --execute  # Interactive deletion of unattached PHP images only
```

## Safety Rules

- `--execute` without explicitly specifying `--stale` or `--images` is **rejected**.
- `--json` combined with `--execute` is **rejected**.
- Volumes, databases, networks, and non-DockerLab resources are **never** deleted.
- Before removing any image, all running and stopped containers (`docker ps -a`) are checked.

---

<div dir="rtl" align="right">

# فارسی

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

</div>
