# Troubleshooting Common Nginx Errors

[English](#english) | [فارسی](#فارسی)

---

# English

- **Port conflict on `docker compose up`:** Ports `80` and `8080` are occupied in the current environment. Use the defaults `8088`/`8443` or set free ports in `.env`.
- **`502 Bad Gateway`:**
  1. Confirm the PHP-FPM container is running (`docker ps`).
  2. Confirm Nginx and PHP-FPM share a network (`docker network inspect dockerlab-proxy`).
  3. Verify the service name and port `9000` in `sites/<site>.conf`.
- **`404` or `File not found` from PHP-FPM:** The `root` path in Nginx must match the **exact** mounted path inside PHP-FPM.
- **`network dockerlab-proxy declared as external, but could not be found`:** Create it once:
  ```bash
  docker network create --label com.dockerlab.managed=true --label com.dockerlab.component=proxy dockerlab-proxy
  ```
- **Validate before reload:** Always run `docker exec dockerlab-nginx nginx -t` before `nginx -s reload`.

---

<div dir="rtl" align="right">

# فارسی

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

</div>
