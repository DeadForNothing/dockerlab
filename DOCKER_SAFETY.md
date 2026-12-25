# Docker Safety Policy (`DOCKER_SAFETY.md`)

[English](#english) | [فارسی](#فارسی)

---

# English

This document is the binding safety contract for all Docker operations in DockerLab.

## 1. Golden Rule: Absolute Data Preservation
**Never assume a Docker volume is unused just because no running container is currently attached to it.** Persistent database volumes remain intact on disk even when stopped or archived.

## 2. Forbidden Commands (Without Explicit Per-Resource Approval)
```bash
docker compose down -v
docker volume rm
docker volume prune
docker system prune --volumes
docker system prune -a
docker rm -v
docker container prune
docker system prune
```

Also requiring explicit confirmation: deleting any volume, DB data, project bind mounts, shared images/networks, unrelated containers, or running destructive SQL (`DROP`, `TRUNCATE`, unrestricted `DELETE`).

## 3. 7-Step Volume Deletion Protocol
1. Check attached containers (`docker ps -a --filter volume=<name>`).
2. Identify exact volume name and owner project/label.
3. Inspect mountpoint/metadata (`docker volume inspect <name>`).
4. Explain exactly what data will be permanently destroyed.
5. Offer a backup method (`mariadb-dump`, `pg_dump`, or archive).
6. State the exact volume name explicitly.
7. Wait for explicit confirmation naming that exact volume.

## 4. Operation Categories
- **Safe:** `docker ps`, `images`, `volume ls`, `network ls`, `inspect`, `logs`, `stats --no-stream`, `system df`, `compose config/ps/logs/up/stop/start/restart`.
- **Caution:** `compose down` (without `-v`), `image rm`/`rmi`, `container rm`, `network rm`, `builder prune`, retagging/rebuilding shared images.
- **Destructive:** permanent deletion of data, volumes, DBs, or project directories (explicit approval required).

## 5. Ownership Labels & Safe Cleanup
- Never rely solely on substring matching; use labels (`com.dockerlab.managed=true`, `com.dockerlab.component`, `com.docker.compose.project`).
- `dev clean` (`cleanup`) and `infrastructure/php/scripts/clean.sh` default to **`--dry-run`**.
- `dev clean --dry-run` counts image references across `running`, `stopped`, `configured`, and **`archived`** projects, and activates `fail-safe` refusal if any `dockerlab.yml` is unreadable. Custom `refcount=0` images are removed only with explicit `--execute --unused-images`.

---

<div dir="rtl" align="right">

# فارسی

این سند مرجع اصلی و اجباری تمام عملیات Docker در DockerLab است.

## ۱. اصل طلایی: حفاظت مطلق از داده‌ها

**هیچ‌وقت فرض نکنید یک Volume بلااستفاده است فقط چون در حال حاضر Container فعالی به آن متصل نیست.**

## ۲. دستورات ممنوع بدون تأیید صریح و موردی

اجرای دستورات `docker compose down -v`، `docker volume rm`، `docker volume prune`، `docker system prune --volumes`، `docker system prune -a`، `docker rm -v`، `docker container prune` و `docker system prune` بدون تأیید صریح کاربر مجاز نیست.

## ۳. پروتکل ۷ مرحله‌ای پیش از حذف هر Volume

1. بررسی کانتینرهای متصل (`docker ps -a --filter volume=<name>`).
2. تشخیص نام دقیق Volume و Label/پروژه مالک.
3. بررسی Mountpoint و متادیتا (`docker volume inspect <name>`).
4. توضیح دقیق داده‌هایی که حذف خواهند شد.
5. ارائه روش Backup (`mariadb-dump` / `pg_dump` / آرشیو).
6. اعلام صریح نام دقیق Volume.
7. صبر تا تأیید صریح کاربر برای همان منبع مشخص (تأییدهای مبهم مثل «اوکی» یا «ادامه بده» مجوز نیستند).

## ۴. دسته‌بندی عملیات و مالکیت بر پایه Label

- **امن:** `ps`، `images`، `volume ls`، `network ls`، `inspect`، `logs`، `stats --no-stream`، `system df`، `compose config/ps/logs/up/stop/start/restart`.
- **نیازمند احتیاط:** `compose down` (بدون `-v`)، `rmi`، `container rm`، `network rm`، `builder prune` و Rebuild ایمیج‌های مشترک.
- **مخرب:** هرگونه حذف دائمی داده، Volume یا پوشه پروژه (فقط با تأیید صریح).
- تشخیص مالکیت فقط بر اساس Label (`com.dockerlab.managed=true`، `org.dockerlab.managed=true`، `com.dockerlab.component`، `com.docker.compose.project`).

## ۵. قوانین پاک‌سازی امن (`dev clean` و `clean.sh`)

- پیش‌فرض همیشه **`--dry-run`** است.
- در `v2.0.0`، دستور `dev clean` ارجاعات ایمیج را در تمام پروژه‌های `running`، `stopped`، `configured` و **`archived`** می‌شمارد و در صورت ناخوانا بودن `dockerlab.yml` یک پروژه، با `fail-safe` متوقف می‌شود. حذف تگ‌های سفارشی `refcount=0` فقط با `--execute --unused-images` انجام می‌گیرد.
- Volumeهای مشترک (`dockerlab_mariadb_data`، `dockerlab_postgres_data`، `dockerlab_redis_data`) و کش‌های مشترک هرگز توسط `clean` حذف نمی‌شوند.

</div>
