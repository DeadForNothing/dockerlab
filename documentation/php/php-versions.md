# نسخه‌های PHP و ماتریس سازگاری

مرجع تعریف نسخه‌ها فایل `infrastructure/php/manifests/versions.json` است.

| نسخه PHP | Base Image رسمی | Tag پایه DockerLab | نسخه تست‌شده | Composer | وضعیت |
| --- | --- | --- | --- | --- | --- |
| `8.3` | `php:8.3-fpm-bookworm` | `dockerlab/php:8.3-base` | `8.3.38` | `2.11.4` | پشتیبانی کامل |
| `8.4` | `php:8.4-fpm-bookworm` | `dockerlab/php:8.4-base` | `8.4.29` | `2.11.4` | پشتیبانی کامل |
| `8.5` | `php:8.5-fpm-bookworm` | `dockerlab/php:8.5-base` | `8.5.14` | `2.11.4` | پشتیبانی کامل |

## ماتریس سازگاری Extensionها

| Extension | نوع | نسخه / منبع | PHP 8.3 | PHP 8.4 | PHP 8.5 |
| --- | --- | --- | --- | --- | --- |
| Core (10 مورد) | Core | `docker-php-ext-install` | بله | بله | بله |
| `Zend OPcache` | Core | کامپایل در 8.3/8.4، **built-in در 8.5** | بله | بله | بله |
| `redis` | Optional | PECL `6.4.0` | بله | بله | بله |
| `imagick` | Optional | PECL `3.8.1` (شامل fix سازگاری 8.5) | بله | بله | بله |
| `soap` | Optional | bundled PHP source | بله | بله | بله |
| `xdebug` | Development | PECL `3.5.3` (PHP 8.0–8.5.99) | بله | بله | بله |

## افزودن نسخه PHP جدید

1. ورودی جدید را در `manifests/versions.json` اضافه کنید.
2. نسخه جدید را به `supported_php_versions` در `manifests/core.json` و موارد سازگار در `manifests/extensions.json` اضافه کنید.
3. با `./scripts/build-base.sh <version>` و `./scripts/build-profile.sh <version> full` تست واقعی انجام دهید.
