# قالب ماژولار Laravel در DockerLab (با پشتیبانی اختیاری Vite / Inertia+React / Queue / Scheduler)

این قالب بدون ساخت Image سفارشی، از همان Imageهای رسمی `dockerlab/php:{8.3,8.4,8.5}`، `dockerlab/nginx:stable`، `dockerlab/apache:stable` و ایمیج پین‌شده `node:24.24.0-alpine` (فقط در صورت فعال‌کردن پروفایل `vite`) استفاده می‌کند.

## ساخت پروژه جدید با `dev` CLI
```bash
dev create laravel my-app --runtime-version 8.4 --web nginx --mode fresh
# یا برای کلون سورس آماده داخل src/:
dev create laravel my-app --mode empty
```

## فعال/غیرفعال‌کردن `vite`، `queue` و `scheduler`
فقط داخل `dockerlab.yml` لیست `profiles` را ویرایش کنید و اجرا نمایید:
```yaml
profiles:
  - vite
  - queue
  - scheduler
```
```bash
dev sync my-app
dev restart my-app
```
با حذف هر پروفایل از `dockerlab.yml` و اجرای مجدد `dev sync` + `dev restart`، کانتینر مربوطه به‌صورت خودکار حذف می‌شود.

## تنظیمات `vite.config.js` برای HMR پشت Docker (پروژه‌های Inertia + React)
```js
server: {
    host: '0.0.0.0',
    port: Number(process.env.VITE_PORT || 5173),
    strictPort: true,
    hmr: {
        host: '127.0.0.1',
    },
},
```

## دستورات کاربردی
```bash
dev run my-app migrate
dev run my-app optimize-clear
dev run my-app test
dev run my-app npm-build
dev exec my-app php -- composer require inertiajs/inertia-laravel
```

- **دو فایل `.env`:** فایل ریشه `.env` فقط تنظیمات Docker Compose را نگه می‌دارد؛ فایل `src/.env` مخصوص Laravel است. هنگام `dev sync` فقط کلیدهای زیرساختی (`DB_*`, `REDIS_*`, `APP_URL`) داخل `src/.env` هم‌گام می‌شوند و **`APP_KEY` و متغیرهای سفارشی دست‌نخورده می‌مانند**.
- **توقف امن:** **هرگز از `docker compose down -v` استفاده نکنید.**
