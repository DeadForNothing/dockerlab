# مرجع اسکریپت‌های مدیریت Nginx

مسیر: `/home/alireza/DockerLab/infrastructure/nginx/scripts/`

| اسکریپت | کاربرد | نوع |
| --- | --- | --- |
| `common.sh` | توابع مشترک، خواندن `manifests/nginx.json`، محاسبه SHA-256 کل تنظیمات | کتابخانه |
| `build.sh` | ساخت یا استفاده مجدد از `dockerlab/nginx:stable` (با `--force`، `--no-cache`، `--print-image`) | Build |
| `inspect.sh` | نمایش نسخه، حجم، Labelها، مقایسه Hash، تست نبود PHP، `nginx -t` (و با `--full-config` اجرای `nginx -T`) و کانتینرهای مرتبط | Read-only |
| `test.sh` | اجرای کامل ۱۰ تست واقعی کانتینر با پاک‌سازی خودکار فقط منابع موقت همین تست (`dl-nginx-test-*`) | Test |

## نمونه‌ها

```bash
cd /home/alireza/DockerLab/infrastructure/nginx
./scripts/build.sh
./scripts/inspect.sh
./scripts/inspect.sh --full-config
./scripts/test.sh
```
