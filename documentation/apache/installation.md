# ساخت، نصب و اجرای Apache

## ساخت Image

```bash
cd /home/alireza/DockerLab/infrastructure/apache
./scripts/build.sh
```

## ایجاد شبکه مشترک (در صورت نبود)

```bash
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy
```

## اجرا و مدیریت

پورت‌های پیش‌فرض بدون تداخل: `127.0.0.1:8082` (HTTP) و `127.0.0.1:8444` (HTTPS). برای تغییر، `.env.example` را به `.env` کپی کنید.

```bash
docker compose up -d
docker compose ps
docker compose logs --tail 50

# Reload بدون قطعی پس از ویرایش sites/*.conf
docker exec dockerlab-apache httpd -t && docker exec dockerlab-apache httpd -k graceful

# توقف ایمن (بدون حذف شبکه external)
docker compose down
```
