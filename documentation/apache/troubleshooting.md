# Troubleshooting Common Apache Errors

[English](#english) | [فارسی](#فارسی)

---

# English

- **`503 Service Unavailable`:** Verify the PHP-FPM container is running and shares a network with Apache.
- **`403` on allowed files:** Ensure `DocumentRoot` has `Require all granted` inside `<Directory>` and the path does not match rules in `deny-hidden-files.conf`.
- **`network dockerlab-proxy not found`:** Create it once with:
  ```bash
  docker network create --label com.dockerlab.managed=true --label com.dockerlab.component=proxy dockerlab-proxy
  ```
- **Port conflict:** Apache defaults to `8082`/`8444` and Nginx to `8088`/`8443`; override them via `.env`.
- **Rewrite (`.htaccess`) errors:** Run `docker exec dockerlab-apache httpd -t` and inspect `/usr/local/apache2/logs/<slug>.error.log`.

---

<div dir="rtl" align="right">

# فارسی

- **خطای `503 Service Unavailable`:** بررسی کنید کانتینر PHP-FPM روشن است و روی شبکه مشترک با Apache قرار دارد.
- **خطای `403` روی فایل‌های مجاز:** مطمئن شوید `DocumentRoot` داخل `<Directory>` دارای `Require all granted` است و مسیر فایل خارج از قوانین `deny-hidden-files.conf` باشد.
- **خطای `network dockerlab-proxy not found`:** یک‌بار با `docker network create --label com.dockerlab.managed=true --label com.dockerlab.component=proxy dockerlab-proxy` بسازید.
- **تداخل پورت:** پیش‌فرض Apache روی `8082`/`8444` و Nginx روی `8088`/`8443` است؛ برای تغییر از `.env` استفاده کنید.
- **بررسی خطاهای Rewrite (`.htaccess`):** ابتدا `docker exec dockerlab-apache httpd -t` و لاگ `/usr/local/apache2/logs/<slug>.error.log` را بررسی کنید.

</div>
