# معماری کلی DockerLab

DockerLab بر پایه اصل **جداسازی مسئولیت‌ها و استفاده مجدد از منابع** طراحی شده است:

1. **لایه PHP Runtime (`infrastructure/php/`)**: پیاده‌سازی‌شده و آماده استفاده.
   - یک Base Image برای هر نسخه PHP (`8.3`, `8.4`, `8.5`).
   - Profile Imageهای لایه‌بندی‌شده بر پایه Content Hash (جلوگیری از ساخت Image تکراری).
   - یک Image مشترک برای هم PHP-FPM و هم PHP-CLI.
2. **لایه ایمنی (`DOCKER_SAFETY.md` و `AGENTS.md`)**: مرجع جلوگیری از حذف ناخواسته داده‌ها و Volumeها.
3. **لایه MCP (`infrastructure/mcp/`)**:
   - سرور `dockerlab-docker-ro` (کاملاً Read-only برای بازرسی ایمن کانتینرها، Imageها، Volumeها، Networkها، لاگ‌ها و Compose).
   - پروفایل رسمی Docker MCP Toolkit به نام `dockerlab` با سرور `docker-docs`.
4. **لایه Nginx مستقل (`infrastructure/nginx/`)**: پیاده‌سازی‌شده و تست‌شده (`dockerlab/nginx:stable` مبتنی بر `nginx:1.30.9-alpine`، فاقد PHP).
   - پشتیبانی از Templateهای `php-site`، `static-site` و `reverse-proxy`.
   - اتصال پویا به PHP-FPM نسخه‌های `8.3`، `8.4` و `8.5` از طریق Docker DNS (`127.0.0.11`) بدون IP ثابت.
   - جداسازی شبکه خصوصی پروژه‌ها از شبکه مشترک `dockerlab-proxy`.
   - مستندات کامل در [nginx/README.md](./nginx/README.md).
5. **لایه Apache مستقل (`infrastructure/apache/`)**: پیاده‌سازی‌شده و تست‌شده (`dockerlab/apache:stable` مبتنی بر `httpd:2.4.72-alpine`، فاقد PHP و `mod_php`، مبتنی بر `mpm_event`).
   - پشتیبانی از Templateهای `php-site` (با `AllowOverride All` و `mod_proxy_fcgi` `disablereuse=on`)، `static-site` و `reverse-proxy`.
   - هم‌زیستی کامل با Nginx روی پورت‌های مستقل `8082` / `8444`.
   - مستندات کامل در [apache/README.md](./apache/README.md).
6. **لایه‌های آینده (رزرو‌شده)**: MariaDB/Redis مشترک، phpMyAdmin، قالب‌های جدید WordPress و Laravel و CLI مرکزی `dev`.

## جریان ساخت Image

```text
php:<version>-fpm-bookworm  +  composer:2.11
                  │
                  ▼  Dockerfile
      dockerlab/php:<version>-base
                  │
                  ▼  Dockerfile.profile + manifests/extensions.json
  dockerlab/php:<version>-p-<hash12>
      ├── dockerlab/php:<version>-<ext1>-<ext2>
      └── dockerlab/php:<version>-<profile_name>
```

## اصول طراحی کلیدی

- **No Duplicate Builds:** ترکیب `redis imagick` و `imagick redis` همیشه به یک Hash و یک Image ID یکسان می‌رسند.
- **Explicit Staleness:** Labelهای Docker هش کامل Base و Profile را نگهداری می‌کنند؛ تغییر در Manifest یا Installer بلافاصله Image قدیمی را `STALE` نشان می‌دهد.
- **Independent Services:** نصب Extension `redis` در PHP به معنای اجرای Redis Server نیست؛ کانتینر Redis Server جداگانه مدیریت می‌شود.
- **Safety by Default:** `clean.sh` همیشه در حالت Dry Run اجرا می‌شود و هیچ‌وقت Volumeها یا منابع خارج از DockerLab را حذف نمی‌کند.
