# مبانی کاربردی Docker (با مثال‌های واقعی DockerLab)

## مفاهیم اصلی

- **Image (تصویر):** قالب فقط-خواندنی شامل سیستم‌عامل، PHP، Extensionها و Composer. مثال: `dockerlab/php:8.5-base` یا `dockerlab/php:8.5-full`.
- **Container (کانتینر):** یک نمونه در حال اجرا (یا متوقف‌شده) از یک Image. اگر Container را حذف کنید، Image همچنان باقی می‌ماند.
- **Volume:** فضای ذخیره‌سازی پایدار که توسط Docker مدیریت می‌شود (مثل `wp-lab_db_data` که داده دیتابیس را حتی پس از حذف Container حفظ می‌کند).
- **Bind Mount:** اتصال مستقیم یک پوشه از هاست (WSL) به داخل Container. مثال: مانت‌کردن `config/development.ini` روی `/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro`.
- **Network:** شبکه مجازی که اجازه می‌دهد کانتینرها با نام سرویس (مثلاً `db:3306`) با هم ارتباط بگیرند.
- **Dockerfile:** دستورالعمل ساخت Image. در DockerLab دو فایل داریم: `Dockerfile` (برای Base) و `Dockerfile.profile` (برای Profileها).
- **Docker Compose:** ابزار تعریف و مدیریت همزمان چند سرویس در فایل `docker-compose.yml` (مثل `templates/wordpress/docker-compose.yml`).
- **Registry:** مخزن نگهداری و دریافت Imageها (مثل Docker Hub برای `php:8.4-fpm-bookworm` و `composer:2.11`).
- **Layer و Build Cache:** هر دستور `RUN`/`COPY` یک لایه می‌سازد. Docker لایه‌های تغییرنکرده را کش می‌کند تا Buildهای بعدی سریع شوند.

## تفاوت دستورات چرخه حیات Container

| دستور | چه کاری می‌کند؟ | اثر روی داده‌ها / Volume |
| --- | --- | --- |
| `docker stop` | کانتینر را متوقف می‌کند (حذف نمی‌کند) | همه چیز حفظ می‌شود |
| `docker start` | کانتینر متوقف‌شده را دوباره روشن می‌کند | همه چیز حفظ می‌شود |
| `docker restart` | سرویس را متوقف و بلافاصله روشن می‌کند | همه چیز حفظ می‌شود |
| `docker rm` | خود Container را حذف می‌کند | Volumeهای نام‌دار حفظ می‌شوند (مگر `-v` بزنید!) |
| `docker compose down` | Containerها و Network پروژه را حذف می‌کند | **Volumeهای نام‌دار حفظ می‌شوند** |
| `docker compose down -v` | Containerها، Network **و Volumeها** را حذف می‌کند | **خطرناک: تمام دیتابیس و داده‌ها پاک می‌شوند!** |

## تفاوت Image و Container

در DockerLab یک Image واحد مثل `dockerlab/php:8.5-redis` می‌تواند همزمان توسط ۱۰ Container (برای ۱۰ پروژه مختلف) استفاده شود. حذف یکی از Containerها هیچ اثری روی Image یا ۹ Container دیگر ندارد.

## رابطه PHP-FPM و PHP-CLI در DockerLab

نیازی به ساخت Image جداگانه برای CLI نیست:

```bash
# PHP-FPM (حالت پیش‌فرض Image)
docker run --rm dockerlab/php:8.5-redis

# PHP-CLI (از همان Image با تغییر entrypoint)
docker run --rm --entrypoint php dockerlab/php:8.5-redis -v
```
