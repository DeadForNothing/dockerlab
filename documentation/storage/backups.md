# Backing Up and Restoring Volumes and Databases

[English](#english) | [فارسی](#فارسی)

---

# English

Always take a backup before any sensitive operation or data migration.

> **CLI (`v2.0.0`) tip:** For managed projects, `dev snapshot {create,list,restore,delete}` provides online MariaDB/PostgreSQL snapshots (`0600` permissions + SHA-256 verification) for both `shared` and `local-db` setups.

## Backing Up Volume Files (`tar` Archive)

```bash
# Reads the volume read-only and writes the archive into the current directory
docker run --rm \
  -v wp-lab_db_data:/source:ro \
  -v "$(pwd):/backup" \
  debian:bookworm-slim \
  tar czf /backup/wp-lab_db_data-$(date +%F).tar.gz -C /source .
```

## Logical MariaDB / MySQL Backup (Recommended for Databases)

```bash
docker exec <db-container> mariadb-dump -u root -p --all-databases > backup-$(date +%F).sql
```

## Restoring a Volume Archive (Into a New Test Volume)

Always restore and verify on a **new** volume first, never directly over the original volume:

```bash
docker volume create wp-lab_db_data_restore_test
docker run --rm \
  -v wp-lab_db_data_restore_test:/target \
  -v "$(pwd):/backup:ro" \
  debian:bookworm-slim \
  tar xzf /backup/wp-lab_db_data-YYYY-MM-DD.tar.gz -C /target
```

---

<div dir="rtl" align="right">

# فارسی

پیش از هرگونه عملیات حساس یا انتقال داده، حتماً Backup بگیرید.

> **نکته CLI (`v2.0.0`):** برای پروژه‌های مدیریت‌شده، دستور `dev snapshot {create,list,restore,delete}` امکان تهیه Snapshot آنلاین از MariaDB و PostgreSQL (با مجوز `0600` و بررسی SHA-256) را برای هر دو حالت `shared` و `local-db` فراهم می‌کند.

## Backup فایل‌های یک Volume (آرشیو tar)

```bash
# فقط‌خواندنی از Volume می‌خواند و فایل آرشیو را در پوشه فعلی می‌سازد
docker run --rm \
  -v wp-lab_db_data:/source:ro \
  -v "$(pwd):/backup" \
  debian:bookworm-slim \
  tar czf /backup/wp-lab_db_data-$(date +%F).tar.gz -C /source .
```

## Backup منطقی MariaDB / MySQL (پیشنهادی برای دیتابیس)

```bash
docker exec <db-container> mariadb-dump -u root -p --all-databases > backup-$(date +%F).sql
```

## Restore آرشیو Volume (در Volume جدید و آزمایشی)

همیشه ابتدا روی یک Volume **جدید** Restore و تست کنید، نه روی Volume اصلی:

```bash
docker volume create wp-lab_db_data_restore_test
docker run --rm \
  -v wp-lab_db_data_restore_test:/target \
  -v "$(pwd):/backup:ro" \
  debian:bookworm-slim \
  tar xzf /backup/wp-lab_db_data-YYYY-MM-DD.tar.gz -C /target
```

</div>
