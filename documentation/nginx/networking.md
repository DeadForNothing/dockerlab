# معماری شبکه و جداسازی پروژه‌ها

DockerLab دو سطح شبکه را از هم جدا می‌کند:

1. **شبکه خصوصی هر پروژه** (مثلاً `project-a-internal`): برای ارتباط داخلی PHP-FPM با دیتابیس (MariaDB) و Redis همان پروژه.
2. **شبکه مشترک Proxy (`dockerlab-proxy`)**: فقط سرویس‌هایی که باید از طریق Nginx در دسترس باشند (مثل کانتینر PHP-FPM هر پروژه) به آن وصل می‌شوند.

```text
dockerlab-proxy (external, label: com.dockerlab.managed=true)
    ├── dockerlab-nginx
    ├── site-a-fpm  ──►  site-a-internal  ──►  site-a-db
    └── site-b-fpm  ──►  site-b-internal  ──►  site-b-db
```

## ایجاد و مدیریت ایمن شبکه مشترک

```bash
# ایجاد یک‌باره با Label مالکیت
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy

# مشاهده تمام کانتینرهای متصل به شبکه
docker network inspect dockerlab-proxy
```

> چون شبکه به‌صورت `external: true` تعریف شده، `docker compose down` روی Nginx آن را حذف یا بازسازی نمی‌کند.

## اتصال و جداسازی دستی یک کانتینر

```bash
docker network connect dockerlab-proxy my-php-fpm
docker network disconnect dockerlab-proxy my-php-fpm
```

در تست واقعی (Test 9)، دو کانتینر `php83` (روی شبکه A) و `php85` (روی شبکه B) نتوانستند مستقیماً به پورت `9000` یکدیگر متصل شوند، در حالی که Nginx به هر دو دسترسی داشت.

## یافته مهم ممیزی شبکه (تفاوت `dockerlab-proxy` مشترک با ایزوله‌سازی کامل)

- اگر دو کانتینر `site-a-fpm` و `site-b-fpm` هر دو هم‌زمان به شبکه مشترک `dockerlab-proxy` متصل شوند، از نظر فنی می‌توانند روی پورت `9000` یکدیگر را ببینند (هرچند دیتابیس و Redis هر پروژه روی شبکه خصوصی `*-internal` کاملاً ایزوله می‌ماند).
- **راه‌حل سخت‌گیرانه‌تر (پیشنهادی برای فاز CLI `dev`):** برای هر پروژه یک شبکه `dl-edge-<project>` اختصاصی بسازید که فقط Nginx/Apache و PHP-FPM همان پروژه به آن متصل شوند. این الگو با زیرساخت آینده Apache نیز کاملاً سازگار است.
