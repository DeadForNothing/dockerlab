# DockerLab Laravel Template

[English](#english) | [فارسی](#فارسی)

---

# English

Modular Laravel stack template using shared `dockerlab/php:{8.3,8.4,8.5}` images, **official pinned `nginx:*-alpine` / `httpd:*-alpine` images with read-only config mounts**, and pinned `node:24.24.0-alpine` (only when `vite` profile is enabled).

## Create a New Project (`v2.0.0`)
```bash
dev create laravel my-app --runtime-version 8.4 --web nginx --mode fresh
dev create laravel my-pg --db postgres --mode fresh
dev create laravel my-local --db postgres --db-version 17.12-alpine --mode fresh
dev create laravel my-existing --mode empty
```

## Optional Profiles (`vite`, `queue`, `scheduler`)
Edit `profiles:` in `dockerlab.yml`, then run `dev sync my-app && dev restart my-app`:
```yaml
profiles:
  - vite
  - queue
  - scheduler
```

## Vite HMR Behind Docker (Inertia + React)
```js
server: {
    host: '0.0.0.0',
    port: Number(process.env.VITE_PORT || 5173),
    strictPort: true,
    hmr: { host: '127.0.0.1' },
},
```

## Useful Commands
```bash
dev run my-app migrate
dev run my-app optimize-clear
dev run my-app test
dev run my-app npm-build
dev service add redis my-app
dev web switch my-app apache
dev upgrade my-app php --version 8.5
dev upgrade my-app web --tag 1.31.11-alpine
```

- **Two `.env` files:** Root `.env` holds Compose config; `src/.env` belongs to Laravel. `dev sync` updates only infra keys (`DB_*`, `REDIS_*`, `APP_URL`) and preserves `APP_KEY` and custom variables.
- **OPcache:** `opcache.revalidate_freq = 0` is configured in `config/php-override.ini`.
- **Safety:** NEVER run `docker compose down -v`.
- **Adopt (`v2.1.0`):** Supports `SOURCE_DIR` (`dev adopt`), outranks `node` for hybrid Laravel + Inertia/React/Vite repos, and inspects `composer.json`, `package.json`, `DB_CONNECTION`, and Redis driver keys without printing secrets.

---

<div dir="rtl" align="right">

# فارسی

قالب ماژولار Laravel در DockerLab که از ایمیج‌های مشترک `dockerlab/php:{8.3,8.4,8.5}`، **ایمیج‌های رسمی پین‌شده `nginx:*-alpine` و `httpd:*-alpine` با mount فقط-خواندنی** و `node:24.24.0-alpine` (فقط هنگام فعال‌بودن `vite`) استفاده می‌کند.

## ساخت پروژه جدید (`v2.0.0`)

- پروژه جدید: `dev create laravel my-app --runtime-version 8.4 --web nginx --mode fresh`
- با PostgreSQL مشترک: `dev create laravel my-pg --db postgres --mode fresh`
- با PostgreSQL ایزوله `local-db`: `dev create laravel my-local --db postgres --db-version 17.12-alpine --mode fresh`
- کلون سورس آماده: `dev create laravel my-existing --mode empty`

## پروفایل‌های اختیاری (`vite`، `queue`، `scheduler`)

در `dockerlab.yml` فهرست `profiles` را ویرایش کرده و سپس `dev sync my-app && dev restart my-app` را اجرا کنید. با حذف هر پروفایل، کانتینر مربوطه به‌صورت خودکار حذف می‌شود.

## دستورات کاربردی

- `dev run my-app migrate`، `optimize-clear`، `test` و `npm-build`
- `dev service add redis my-app` (افزودن Redis بدون بازنویسی `APP_KEY`)
- `dev web switch my-app apache` و `dev upgrade my-app web --tag 1.31.11-alpine`
- `dev upgrade my-app php --version 8.5` (با بررسی `composer.json` و Rollback خودکار)

## نکات مهم

- فایل ریشه `.env` فقط برای Compose است و `src/.env` مخصوص Laravel. در `dev sync` مقدار `APP_KEY` و کلیدهای سفارشی دست‌نخورده می‌مانند.
- `opcache.revalidate_freq = 0` در `config/php-override.ini` تنظیم شده است.
- هرگز `docker compose down -v` اجرا نکنید.
- **اتصال پروژه موجود (`v2.1.0`):** پشتیبانی از `SOURCE_DIR` (`dev adopt`)؛ اولویت بالاتر از `node` برای پروژه‌های ترکیبی Laravel + Inertia/React/Vite و بررسی `composer.json`، `package.json`، `DB_CONNECTION` و کلیدهای Redis بدون چاپ Secret.

</div>
