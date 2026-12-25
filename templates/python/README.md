# قالب ماژولار Python در DockerLab (FastAPI / Django / Worker)

این قالب از ایمیج رسمی پین‌شده **`python:3.13.18-slim-bookworm`** استفاده می‌کند و پکیج‌های هر پروژه داخل **`./src/.venv`** (با مالکیت کاربر میزبان `1000:1000`) نگهداری می‌شوند — بدون نیاز به ساخت Image جدید برای هر پروژه.

> به‌صورت پیش‌فرض **`webserver: none`** است و پورت `APP_PORT` (پیش‌فرض `8000`) مستقیماً به `127.0.0.1` متصل می‌شود.

## ساخت پروژه جدید با `dev` CLI
```bash
dev create python my-api --mode fresh
# انتخاب دیتابیس (پیش‌فرض mariadb):
dev create python my-api --db postgres
dev create python my-api --db none
# یا برای کلون سورس آماده (Django / FastAPI / اسکریپت):
dev create python my-api --mode empty
```
> **نکته PostgreSQL:** در حالت `--db postgres` مقدار `DATABASE_URL=postgresql://...` در `src/.env` تولید می‌شود؛ برای اتصال از برنامه پایتون درایور **`psycopg[binary]`** (یا `asyncpg`) را به `src/requirements.txt` اضافه کرده و `dev run my-api install` بزنید.

## افزودن پکیج بدون Rebuild Image
1. پکیج را به `src/requirements.txt` اضافه کنید.
2. دستور زیر را اجرا کنید:
   ```bash
   dev run my-api install
   dev run my-api freeze
   ```

## فعال/غیرفعال‌کردن پروفایل `worker`
در `dockerlab.yml` پروفایل `worker` را اضافه یا حذف کنید و اجرا نمایید:
```yaml
profiles:
  - worker
```
```bash
dev sync my-api
dev restart my-api
```
> **سفارشی‌سازی فرمان اجرا (مثلاً Django):** متغیرهای `APP_CMD` و `WORKER_CMD` را در `.env` ریشه پروژه تنظیم کنید (مثلاً `APP_CMD=python manage.py runserver 0.0.0.0:8000`).

## فایل‌های `.env` و ایمنی
- فایل ریشه `.env` فقط تنظیمات Docker Compose را نگه می‌دارد؛ فایل `src/.env` مخصوص برنامه است و هنگام `dev sync` کلیدهای زیرساختی + `DATABASE_URL` و `REDIS_URL` (با URL-encoding امن) هم‌گام می‌شوند در حالی که **`APP_SECRET` و متغیرهای سفارشی کاربر کاملاً حفظ می‌شوند**.
- هنگام `dev archive my-api --dump-db`، پوشه‌های `src/` و `src/.venv/` کاملاً حفظ می‌شوند و فقط کانتینرها و شبکه `dl-edge-my-api` حذف می‌شوند.
- **هرگز از `docker compose down -v` استفاده نکنید.**
