# راهنمای Full Images (توسعه کامل)

Profile **`full`** در DockerLab به‌عنوان یک **Development Full Image** تعریف شده است و **مناسب Production نیست** (چون `xdebug` و ابزارهای توسعه را شامل می‌شود).

## تعریف پویا و مبتنی بر Manifest

در فایل `infrastructure/php/profiles/full.json`:

```json
{
  "name": "full",
  "include_all_supported": true,
  "development_profile": true,
  "production_safe": false,
  "extensions": []
}
```

با این طراحی، هر زمان یک Extension جدید با `status: "supported"` به `manifests/extensions.json` اضافه شود:
- `resolve-profile.sh` و `build-profile.sh` به‌طور خودکار آن را برای نسخه‌های PHP سازگار در `full` قرار می‌دهند.
- اگر Extensionی با نسخه خاصی از PHP سازگار نباشد، **بی‌صدا رد نمی‌شود**؛ در خروجی JSON فیلد `incompatible_extensions` و در خروجی متنی یک هشدار واضح چاپ می‌شود.
- Hash و Labelهای Image همیشه فهرست واقعی Extensionهای نصب‌شده را منعکس می‌کنند.

## Imageهای Full موجود

| Image | نسخه PHP | Extensionهای Optional/Dev | Composer | Production Safe؟ |
| --- | --- | --- | --- | --- |
| `dockerlab/php:8.3-full` | 8.3.38 | `imagick`, `redis`, `soap`, `xdebug` | 2.11.4 | خیر |
| `dockerlab/php:8.4-full` | 8.4.29 | `imagick`, `redis`, `soap`, `xdebug` | 2.11.4 | خیر |
| `dockerlab/php:8.5-full` | 8.5.14 | `imagick`, `redis`, `soap`, `xdebug` | 2.11.4 | خیر |

## ساخت و تست واقعی Full Image

```bash
./scripts/build-profile.sh 8.3 full
./scripts/build-profile.sh 8.4 full
./scripts/build-profile.sh 8.5 full

# تست داخل Container واقعی:
docker run --rm --entrypoint php dockerlab/php:8.5-full -v
docker run --rm --entrypoint php dockerlab/php:8.5-full -m
docker run --rm --entrypoint php dockerlab/php:8.5-full --ri redis
docker run --rm --entrypoint php dockerlab/php:8.5-full --ri imagick
docker run --rm --entrypoint php dockerlab/php:8.5-full --ri soap
docker run --rm --entrypoint php dockerlab/php:8.5-full --ri xdebug
docker run --rm --entrypoint composer dockerlab/php:8.5-full --version
docker run --rm --entrypoint php-fpm dockerlab/php:8.5-full -tt
```
