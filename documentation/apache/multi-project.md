# اجرای هم‌زمان چند پروژه (Multi-Project)

یک کانتینر `dockerlab-apache` به‌طور هم‌زمان پروژه‌هایی با نسخه‌های مختلف PHP را سرویس می‌دهد:

| پروژه | Host | مسیر | Upstream | Image |
| --- | --- | --- | --- | --- |
| Project A | `site-a.local` | `/var/www/site-a` | `site-a-fpm:9000` | `dockerlab/php:8.3-base` |
| Project B | `site-b.local` | `/var/www/site-b` | `site-b-fpm:9000` | `dockerlab/php:8.5-base` |
| Project C | `site-c.local` | `/var/www/site-c` | `site-c-fpm:9000` | `dockerlab/php:8.4-full` |

هر پروژه لاگ مستقل (`/usr/local/apache2/logs/<slug>.access.log` و `.error.log`)، `DocumentRoot` مستقل و `LimitRequestBody` مستقل دارد. توقف یکی از PHP-FPMها هیچ اثری روی پروژه‌های دیگر نمی‌گذارد.
