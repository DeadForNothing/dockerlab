# ساخت، نصب و اجرای Nginx

## پیش‌نیازها
- Docker Engine / Desktop فعال (بررسی‌شده: `29.10.2`)
- Docker Compose (بررسی‌شده: `v5.8.1`)
- Imageهای PHP فاز قبل (در صورت اتصال به PHP-FPM)

## 1. ساخت Image

```bash
cd /home/alireza/DockerLab/infrastructure/nginx
./scripts/build.sh
```

این اسکریپت `dockerlab/nginx:stable` را از `nginx:1.30.9-alpine` می‌سازد و Hash پیکربندی را در Label ذخیره می‌کند. در اجرای بعدی اگر تغییری نباشد، همان Image را Reuse می‌کند.

## 2. ایجاد شبکه مشترک (فقط یک‌بار)

```bash
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy
```

چون این شبکه در `docker-compose.yml` به‌صورت `external: true` تعریف شده، اجرای `docker compose down` روی Nginx آن را حذف نمی‌کند.

## 3. تنظیم پورت‌ها (در صورت نیاز)

در ممیزی محیط فعلی WSL، پورت‌های `80` و `8080` اشغال بودند؛ به همین دلیل پورت‌های پیش‌فرض بدون تداخل در `docker-compose.yml` عبارتند از:
- HTTP: `127.0.0.1:8088`
- HTTPS: `127.0.0.1:8443`

برای تغییر پورت (مثلاً وقتی `80`/`443` آزاد شدند):

```bash
cp .env.example .env
# ویرایش NGINX_HTTP_PORT و NGINX_HTTPS_PORT
```

## 4. اجرا و توقف

```bash
docker compose up -d
docker compose ps
docker compose logs --tail 50

# توقف ایمن (بدون حذف شبکه یا داده)
docker compose stop
docker compose down
```
