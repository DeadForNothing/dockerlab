# DockerLab Independent Nginx Infrastructure

[English](#english) | [فارسی](#فارسی)

---

# English

Reusable, standalone Nginx (`1.30.9-alpine`) web server and reverse proxy configuration for DockerLab.

- **Read-only mount compatible (`v2.0.0`):** New WordPress/Laravel templates mount `config/`, `snippets/`, and `conf.d/` read-only onto official pinned `nginx:*-alpine` images (no rebuild required for tag upgrades via `dev upgrade <project> web --tag`).
- **Zero PHP inside Nginx** — connects dynamically to PHP-FPM (`8.3`, `8.4`, `8.5`) over Docker DNS (`127.0.0.11`).
- **Legacy image (`dockerlab/nginx:stable`):** Still buildable via `./scripts/build.sh` for backward compatibility with older projects.
- **Safe defaults:** `server_tokens off`, hidden/sensitive files blocked, PHP execution blocked in `uploads/` and `storage/app/public/`, graceful `SIGQUIT`, built-in `/healthz` healthcheck.

```bash
cd ~/DockerLab/infrastructure/nginx
./scripts/build.sh    # legacy baked image only
./scripts/test.sh
./scripts/inspect.sh
```

Full documentation: [../../documentation/nginx/README.md](../../documentation/nginx/README.md)

---

<div dir="rtl" align="right">

# فارسی

پیکربندی مستقل و قابل استفاده مجدد وب‌سرور Nginx (`1.30.9-alpine`) و reverse proxy در DockerLab.

- **سازگار با mount فقط-خواندنی (`v2.0.0`):** قالب‌های جدید WordPress/Laravel فایل‌های `config/`، `snippets/` و `conf.d/` را به‌صورت `:ro` روی ایمیج رسمی `nginx:*-alpine` مانت می‌کنند.
- **کاملاً بدون PHP:** از طریق Docker DNS (`127.0.0.11`) به PHP-FPM نسخه‌های `8.3`، `8.4` و `8.5` متصل می‌شود.
- **ایمیج قدیمی (`dockerlab/nginx:stable`):** برای سازگاری با پروژه‌های قبلی همچنان از طریق `./scripts/build.sh` قابل ساخت است.
- مستندات کامل: [../../documentation/nginx/README.md](../../documentation/nginx/README.md)

</div>
