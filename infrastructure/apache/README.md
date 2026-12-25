# DockerLab Independent Apache Infrastructure

[English](#english) | [فارسی](#فارسی)

---

# English

Reusable, standalone Apache 2.4 (`httpd:2.4.72-alpine`) web server and FastCGI proxy configuration for DockerLab.

- **Read-only mount compatible (`v2.0.0`):** New WordPress/Laravel templates mount `config/`, `modules/`, `snippets/`, `conf.d/`, and `htdocs/healthz` read-only onto official pinned `httpd:*-alpine` images (no rebuild required for tag upgrades via `dev upgrade <project> web --tag`).
- **Zero PHP / Zero `mod_php` inside Apache** — runs `mpm_event` and connects dynamically to PHP-FPM (`8.3`, `8.4`, `8.5`) via `mod_proxy_fcgi` (`disablereuse=on`).
- **Legacy image (`dockerlab/apache:stable`):** Still buildable via `./scripts/build.sh` for backward compatibility with older projects.
- **Safe defaults:** `ServerTokens Prod`, `ServerSignature Off`, `TraceEnable Off`, `Options -Indexes`, dotfiles blocked, PHP in `uploads/` and `storage/app/public/` blocked, `/healthz` healthcheck.

```bash
cd ~/DockerLab/infrastructure/apache
./scripts/build.sh    # legacy baked image only
./scripts/inspect.sh
./scripts/test.sh
```

Full documentation: [../../documentation/apache/README.md](../../documentation/apache/README.md)

---

<div dir="rtl" align="right">

# فارسی

پیکربندی مستقل و قابل استفاده مجدد وب‌سرور Apache 2.4 (`httpd:2.4.72-alpine`) و پروکسی FastCGI در DockerLab.

- **سازگار با mount فقط-خواندنی (`v2.0.0`):** قالب‌های جدید WordPress/Laravel فایل‌های `config/`، `modules/`، `snippets/`، `conf.d/` و `htdocs/healthz` را به‌صورت `:ro` روی ایمیج رسمی `httpd:*-alpine` مانت می‌کنند.
- **کاملاً بدون PHP و `mod_php`:** با `mpm_event` و `mod_proxy_fcgi` به PHP-FPM نسخه‌های `8.3`، `8.4` و `8.5` متصل می‌شود.
- **ایمیج قدیمی (`dockerlab/apache:stable`):** برای سازگاری با پروژه‌های قبلی همچنان از طریق `./scripts/build.sh` قابل ساخت است.
- مستندات کامل: [../../documentation/apache/README.md](../../documentation/apache/README.md)

</div>
