# قالب ماژولار Node.js در DockerLab (Express / Fastify / NestJS / Next.js / Nuxt / React/Vite)

این قالب از ایمیج محلی پین‌شده **`node:24.24.0-alpine`** استفاده می‌کند (بدون نیاز به دانلود یا ساخت Image جدید) و وابستگی‌های هر پروژه داخل `./src/node_modules` با مالکیت `1000:1000` نگهداری می‌شوند.

## ساخت پروژه جدید با `dev` CLI
```bash
dev create node my-node-app --mode fresh
# یا برای کلون سورس آماده (Next.js / Nuxt / NestJS / React+Vite):
dev create node my-node-app --mode empty
```

## نمونه تنظیمات `APP_CMD` و `APP_INTERNAL_PORT` در `.env` ریشه پروژه

| فریم‌ورک | `APP_INTERNAL_PORT` | `APP_CMD` پیشنهادی |
|---|---|---|
| **Express / Fastify (ESM)** | `3000` | `npm run dev` (یا `node --watch --env-file-if-exists=.env server.mjs`) |
| **NestJS** | `3000` | `npm run start:dev` |
| **Next.js** | `3000` | `npx next dev -H 0.0.0.0 -p 3000` |
| **Nuxt** | `3000` | `npx nuxi dev --host 0.0.0.0 --port 3000` |
| **React / Vite مستقل** | `5173` | `npx vite --host 0.0.0.0 --port 5173` |

> **نکته امنیت برای پروژه‌های فرانت‌اند خالص (React/Vite بدون DB/Redis):** در `dockerlab.yml` سرویس‌های `mariadb` و `redis` را `enabled: false` کنید و در `compose.yml` پروژه اتصال `dockerlab-services` را حذف نمایید تا کانتینر فرانت‌اند به دیتابیس و Redis مشترک دسترسی نداشته باشد.

## فعال/غیرفعال‌کردن پروفایل `worker`
در `dockerlab.yml`:
```yaml
profiles:
  - worker
```
```bash
dev sync my-node-app
dev restart my-node-app
```

## دستورات کاربردی
```bash
dev run my-node-app install
dev run my-node-app build
dev run my-node-app test
dev run my-node-app shell
```
- **هرگز از `docker compose down -v` استفاده نکنید.**
