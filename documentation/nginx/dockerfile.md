# بررسی Dockerfile و Manifest

## پایه پین‌شده (بدون `latest`)

در [Dockerfile](../../infrastructure/nginx/Dockerfile) و [manifests/nginx.json](../../infrastructure/nginx/manifests/nginx.json):

- Base Image: `nginx:1.30.9-alpine` (نسخه دقیق Nginx `1.30.9`، digest پین‌شده `sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce`)
- Tag خروجی: `dockerlab/nginx:stable`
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
