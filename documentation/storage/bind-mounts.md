# Bind Mountها

در DockerLab از Bind Mount برای اتصال کد پروژه و فایل‌های تنظیمات PHP به Container استفاده می‌شود:

```yaml
volumes:
  # کد پروژه (Read-Write)
  - ./src:/var/www/html
  # تنظیمات محیطی (Read-Only)
  - /home/alireza/DockerLab/infrastructure/php/config/development.ini:/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro
  # Override اختصاصی پروژه (Read-Only)
  - ./docker/php.ini:/usr/local/etc/php/conf.d/99-project.ini:ro
```

**نکته:** همواره برای فایل‌های کانفیگ از پسوند `:ro` (فقط-خواندنی) استفاده کنید و کد پروژه‌ها را برای بهترین کارایی داخل فایل‌سیستم لینوکسی WSL (`/home/alireza/...`) نگه دارید، نه `/mnt/c/...`.
