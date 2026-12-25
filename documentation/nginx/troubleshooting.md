# عیب‌یابی خطاهای رایج Nginx

- **تداخل پورت هنگام `docker compose up`:** در محیط فعلی پورت‌های `80` و `8080` اشغال‌اند. از پیش‌فرض `8088` و `8443` استفاده کنید یا در `.env` مقدار آزاد بگذارید.
- **خطای `502 Bad Gateway`:**
  1. بررسی کنید کانتینر PHP-FPM در حال اجراست (`docker ps`).
  2. بررسی کنید Nginx و PHP-FPM روی یک شبکه مشترک هستند (`docker network inspect dockerlab-proxy`).
  3. نام سرویس و پورت `9000` داخل `sites/<site>.conf` را چک کنید.
- **خطای `404` یا `File not found` از PHP-FPM:** مسیر `root` داخل Nginx باید **دقیقاً** همان مسیر Mount شده داخل کانتینر PHP-FPM باشد.
- **خطای `network dockerlab-proxy declared as external, but could not be found`:** شبکه را یک‌بار بسازید:
  ```bash
  docker network create --label com.dockerlab.managed=true --label com.dockerlab.component=proxy dockerlab-proxy
  ```
- **تست تغییرات قبل از Reload:** همیشه ابتدا `docker exec dockerlab-nginx nginx -t` و سپس `nginx -s reload` اجرا کنید.
