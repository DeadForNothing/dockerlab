# Backup و Restore Volumeها و دیتابیس

پیش از هرگونه عملیات حساس یا انتقال داده، حتماً Backup بگیرید.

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
