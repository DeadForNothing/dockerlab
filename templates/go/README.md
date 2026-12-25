# قالب ماژولار Go در DockerLab (`templates/go/`)

> **وضعیت:** **تست‌شده زنده End-to-End** روی `golang:1.27.5-alpine` (همراه `--db postgres`، کش مشترک `1000:1000`، `pg_dump`/`psql` و JSON فارسی).

این قالب از ایمیج رسمی و پین‌شده `golang:1.27.5-alpine` بدون ساخت ایمیج اختصاصی برای هر پروژه استفاده می‌کند.

## ساخت پروژه جدید

```bash
dev create go my-go-api              # پیش‌فرض mariadb — اسکلت پایه net/http با /healthz
dev create go my-go-api --db postgres # ساخت خودکار DB/Role در PostgreSQL 18 + DATABASE_URL
dev create go my-go-api --db none     # بدون دیتابیس
dev create go my-go-api --mode empty  # خالی برای کلون کردن ریپوی GitHub در src/
```

## Hookهای کاربردی

```bash
dev run my-go-api tidy    # go mod tidy (با حذف خودکار متغیرهای پروکسی میزبان)
dev run my-go-api build   # go build ./...
dev run my-go-api test    # go test ./...
dev run my-go-api shell   # ورود به شل کانتینر app
```

## کش مشترک Go و مالکیت `1000:1000`

برای جلوگیری از دانلود تکراری ماژول‌ها بین پروژه‌ها، دو Volume مشترک در نظر گرفته شده است:
- `dockerlab_go_mod_cache` → `/go-cache/pkg/mod`
- `dockerlab_go_build_cache` → `/go-cache/build`

هوک `adapter.sh` هنگام ساخت/همگام‌سازی، این Volumeها را ایجاد و مالکیت آن‌ها را روی `${HOST_UID}:${HOST_GID}` (`1000:1000`) تنظیم می‌کند تا کاربر غیرریشه بدون خطای Permission کار کند.

اگر Volumeها را دستی ساختید، یک‌بار مالکیت آن‌ها را اصلاح کنید:

```bash
docker run --rm --user 0:0 \
  -v dockerlab_go_mod_cache:/go-cache/pkg/mod \
  -v dockerlab_go_build_cache:/go-cache/build \
  golang:1.27.5-alpine chown -R 1000:1000 /go-cache/pkg/mod /go-cache/build
```

## تنظیم Hot-reload با `air`

برای reload خودکار در توسعه محلی:
1. ابزار `air` را داخل Volume کش مشترک نصب کنید (در `GOPATH/bin`) یا با `go run github.com/air-verse/air@latest` اجرا کنید.
2. فایل `.env` ریشه پروژه را ویرایش کرده و تنظیم کنید:
   ```env
   APP_CMD=go run github.com/air-verse/air@latest
   ```
3. سپس `dev restart my-go-api` را اجرا کنید.

## استفاده با PostgreSQL

کافی است هنگام ساخت پروژه فلگ `--db postgres` را بدهید تا CLI به‌صورت خودکار سرویس `dockerlab-postgres` را (بدون دست‌زدن به سرویس‌های دیگر) بالا بیاورد، دیتابیس و Role مجزا بسازد، `DATABASE_URL=postgresql://...` را در `src/.env` بنویسد و در `dev archive --dump-db` / `dev restore --restore-db` از `pg_dump`/`psql` استفاده کند:

```bash
dev create go my-go-api --db postgres
```

## پروفایل اختیاری `worker`

برای فعال‌کردن پردازشگر پس‌زمینه (`src/cmd/worker/main.go` یا `WORKER_CMD`):

```yaml
profiles: [worker]
```

سپس:

```bash
dev sync my-go-api && dev restart my-go-api
```
