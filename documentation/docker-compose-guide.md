# راهنمای Docker Compose در DockerLab

برای مشاهده نمونه فعال Compose در زیرساخت جدید می‌توانید فایل [infrastructure/nginx/docker-compose.yml](../infrastructure/nginx/docker-compose.yml) را ببینید.
*(قالب قدیمی `templates/wordpress/docker-compose.yml` در ممیزی فاز ۲ حذف شد و قالب جدید WordPress بر پایه PHP و Nginx/Apache مستقل در مراحل آینده اضافه خواهد شد.)*

## استفاده از Imageهای PHP DockerLab در Compose

```yaml
services:
  php:
    image: dockerlab/php:8.3-imagick-redis
    restart: unless-stopped
    volumes:
      - ./src:/var/www/html
      # انتخاب محیط development یا production:
      - /home/alireza/DockerLab/infrastructure/php/config/development.ini:/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro
      # Override اختصاصی پروژه (اختیاری):
      - ./php-override.ini:/usr/local/etc/php/conf.d/99-project.ini:ro
    environment:
      # برای Profileهای دارای Xdebug (پیش‌فرض off است):
      XDEBUG_MODE: "debug,develop"
```

## دستورات امن روزمره Compose

```bash
# بررسی تنظیمات نهایی پس از اعمال متغیرهای .env
docker compose config

# مشاهده وضعیت سرویس‌ها
docker compose ps

# روشن‌کردن سرویس‌ها در پس‌زمینه
docker compose up -d

# مشاهده لاگ‌های زنده یا محدود
docker compose logs -f --tail 100

# توقف بدون حذف
docker compose stop

# حذف Containerها و Network با حفظ کامل Volumeها
docker compose down
```

> **هشدار:** هرگز بدون تأیید صریح از `docker compose down -v` استفاده نکنید؛ این دستور Volumeهای دیتابیس (مثل `wp-lab_db_data`) را حذف می‌کند.
