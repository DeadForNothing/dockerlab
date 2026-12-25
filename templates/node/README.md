# DockerLab Node.js Template

[English](#english) | [فارسی](#فارسی)

---

# English

Modular Node.js template (Express, Fastify, NestJS, Next.js, Nuxt, standalone React/Vite) running on pinned **`node:24.24.0-alpine`**. Dependencies live in `./src/node_modules` (`1000:1000`) — no per-project image builds.

## Create a New Project (`v2.0.0`)
```bash
dev create node my-node-app --mode fresh
dev create node my-fe --db none
dev create node my-pg --db postgres --db-version 17.12-alpine
dev create node my-existing --mode empty
```

## Framework `APP_CMD` / `APP_INTERNAL_PORT` Presets (Root `.env`)

| Framework | `APP_INTERNAL_PORT` | Suggested `APP_CMD` |
| :--- | :---: | :--- |
| **Express / Fastify (ESM)** | `3000` | `npm run dev` (or `node --watch --env-file-if-exists=.env server.mjs`) |
| **NestJS** | `3000` | `npm run start:dev` |
| **Next.js** | `3000` | `npx next dev -H 0.0.0.0 -p 3000` |
| **Nuxt** | `3000` | `npx nuxi dev --host 0.0.0.0 --port 3000` |
| **Standalone React / Vite** | `5173` | `npx vite --host 0.0.0.0 --port 5173` |

## Optional `worker` Profile & Hooks
Add `profiles: [worker]` in `dockerlab.yml` and run `dev sync my-node-app && dev restart my-node-app`.
```bash
dev run my-node-app install
dev run my-node-app build
dev run my-node-app test
dev run my-node-app shell
```
- **Pure frontend isolation:** For frontend-only apps (React/Vite without DB/Redis), set `enabled: false` for services in `dockerlab.yml` and remove `dockerlab-services` from the project's `compose.yml`.
- **Safety:** NEVER run `docker compose down -v`.
- **Adopt (`v2.1.0`):** Supports `SOURCE_DIR` (`dev adopt`), detects `package.json` (yields to `laravel` on hybrid repos), and lists frameworks/scripts via `inspect`.

---

<div dir="rtl" align="right">

# فارسی

قالب ماژولار Node.js (Express، Fastify، NestJS، Next.js، Nuxt و React/Vite مستقل) روی ایمیج پین‌شده **`node:24.24.0-alpine`**. وابستگی‌ها داخل `./src/node_modules` با مالکیت `1000:1000` نگهداری می‌شوند.

## ساخت پروژه جدید (`v2.0.0`)

- پروژه جدید: `dev create node my-node-app --mode fresh`
- فرانت‌اند بدون دیتابیس: `dev create node my-fe --db none`
- با دیتابیس ایزوله `local-db`: `dev create node my-pg --db postgres --db-version 17.12-alpine`
- کلون سورس آماده: `dev create node my-existing --mode empty`

## تنظیمات پیشنهادی فریم‌ورک‌ها در `.env` ریشه

| فریم‌ورک | `APP_INTERNAL_PORT` | `APP_CMD` پیشنهادی |
| :--- | :---: | :--- |
| **Express / Fastify (ESM)** | `3000` | `npm run dev` |
| **NestJS** | `3000` | `npm run start:dev` |
| **Next.js** | `3000` | `npx next dev -H 0.0.0.0 -p 3000` |
| **Nuxt** | `3000` | `npx nuxi dev --host 0.0.0.0 --port 3000` |
| **React / Vite مستقل** | `5173` | `npx vite --host 0.0.0.0 --port 5173` |

## پروفایل `worker`، هوک‌ها و ایمنی

- فعال‌سازی `worker`: افزودن `profiles: [worker]` در `dockerlab.yml` و اجرای `dev sync` + `dev restart`.
- هوک‌ها: `install`، `build`، `test` و `shell` (`dev run my-node-app <hook>`).
- برای پروژه‌های فرانت‌اند خالص، اتصال `dockerlab-services` را از `compose.yml` پروژه بردارید.
- هرگز `docker compose down -v` اجرا نکنید.
- **اتصال پروژه موجود (`v2.1.0`):** پشتیبانی از `SOURCE_DIR` و تشخیص `package.json` (در پروژه‌های ترکیبی اولویت با `laravel` است) و فریم‌ورک‌ها در `dev adopt`.

</div>
