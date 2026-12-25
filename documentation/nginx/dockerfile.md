# Nginx Dockerfile & Manifest Review

[English](#english) | [فارسی](#فارسی)

---

# English

> **v2.0.0 image model:** `v2.0.0` templates mount base configs read-only (`:ro`) directly onto official pinned `nginx:*-alpine` images (no custom Nginx rebuild required). The Dockerfile and legacy `dockerlab/nginx:stable` image remain supported for older projects and standalone builds.

## Pinned Base Image (No `latest`)

In [Dockerfile](../../infrastructure/nginx/Dockerfile) and [manifests/nginx.json](../../infrastructure/nginx/manifests/nginx.json):

- Base Image: `nginx:1.30.9-alpine` (exact Nginx version `1.30.9`, pinned digest `sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce`)
- Legacy Output Tag: `dockerlab/nginx:stable`
- **No PHP:** No extra packages installed; `wget`, `curl`, and `envsubst` are already included in Alpine Nginx.
- **Graceful shutdown:** `STOPSIGNAL SIGQUIT`.
- **Build-time validation:** Runs `nginx -t` at the end of the build to prevent broken images.

## Standard Labels

```text
com.dockerlab.managed=true
com.dockerlab.component=nginx
com.dockerlab.version=stable
com.dockerlab.nginx.version=1.30.9
com.dockerlab.schema.version=1
com.dockerlab.manifest.hash=<sha256>
```

## Built-in Healthcheck

```dockerfile
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1 || exit 1
```

---

<div dir="rtl" align="right">

# فارسی

> **مدل Image در `v2.0.0`:** قالب‌های `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) مستقیماً روی Image رسمی و پین‌شده `nginx:*-alpine` مانت می‌کنند. Dockerfile و Image قدیمی `dockerlab/nginx:stable` همچنان برای پروژه‌های قدیمی‌تر و اجرای مستقل پشتیبانی می‌شوند.

## پایه پین‌شده (بدون `latest`)

در [Dockerfile](../../infrastructure/nginx/Dockerfile) و [manifests/nginx.json](../../infrastructure/nginx/manifests/nginx.json):

- Base Image: `nginx:1.30.9-alpine` (نسخه دقیق Nginx `1.30.9`، digest پین‌شده `sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce`)
- Tag خروجی (legacy): `dockerlab/nginx:stable`
- **بدون PHP:** هیچ پکیج اضافی نصب نمی‌شود؛ `wget`، `curl` و `envsubst` از قبل داخل Alpine Nginx هستند.
- **خاموش‌شدن اصولی:** `STOPSIGNAL SIGQUIT` برای Graceful Shutdown.
- **بررسی صحت در Build:** دستور `nginx -t` در انتهای Build اجرا می‌شود تا Image معیوب ساخته نشود.

## Labelهای استاندارد

```text
com.dockerlab.managed=true
com.dockerlab.component=nginx
com.dockerlab.version=stable
com.dockerlab.nginx.version=1.30.9
com.dockerlab.schema.version=1
com.dockerlab.manifest.hash=<sha256>
```

## Healthcheck داخلی

```dockerfile
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1 || exit 1
```

</div>
