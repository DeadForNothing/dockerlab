# Bind Mounts

[English](#english) | [فارسی](#فارسی)

---

# English

DockerLab uses bind mounts to attach project source code and PHP configuration files into containers:

```yaml
volumes:
  # Project source code (Read-Write)
  - ./src:/var/www/html
  # Environment configuration (Read-Only)
  - ~/DockerLab/infrastructure/php/config/development.ini:/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro
  # Project-specific override (Read-Only)
  - ./docker/php.ini:/usr/local/etc/php/conf.d/99-project.ini:ro
```

**Tip:** Always append `:ro` (read-only) for config files, and keep project source code inside the Linux WSL filesystem (`~/...`) rather than `/mnt/c/...` for best performance.

---

<div dir="rtl" align="right">

# فارسی

در DockerLab از Bind Mount برای اتصال کد پروژه و فایل‌های تنظیمات PHP به Container استفاده می‌شود:

```yaml
volumes:
  # کد پروژه (Read-Write)
  - ./src:/var/www/html
  # تنظیمات محیطی (Read-Only)
  - ~/DockerLab/infrastructure/php/config/development.ini:/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro
  # Override اختصاصی پروژه (Read-Only)
  - ./docker/php.ini:/usr/local/etc/php/conf.d/99-project.ini:ro
```

**نکته:** همواره برای فایل‌های کانفیگ از پسوند `:ro` (فقط-خواندنی) استفاده کنید و کد پروژه‌ها را برای بهترین کارایی داخل فایل‌سیستم لینوکسی WSL (`~/...`) نگه دارید، نه `/mnt/c/...`.

</div>
