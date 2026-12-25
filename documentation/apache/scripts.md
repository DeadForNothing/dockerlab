# مرجع اسکریپت‌های مدیریت Apache

مسیر: `/home/alireza/DockerLab/infrastructure/apache/scripts/`

| اسکریپت | کاربرد | نوع |
| --- | --- | --- |
| `common.sh` | توابع مشترک، خواندن `manifests/apache.json` و محاسبه SHA-256 کل تنظیمات | کتابخانه |
| `build.sh` | ساخت یا استفاده مجدد از `dockerlab/apache:stable` (`--force`, `--no-cache`, `--print-image`) | Build |
| `inspect.sh` | نمایش Metadata، Hash، نبود PHP، `httpd -v/-t/-S/-M` (و `--verbose` برای `httpd -V`) | Read-only |
| `test.sh` | اجرای کامل ۱۸ تست واقعی کانتینر شامل هم‌زیستی با Nginx و پاک‌سازی خودکار منابع موقت تست | Test |
