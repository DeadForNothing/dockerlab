# PHP Full Images Guide (Full Development)

[English](#english) | [فارسی](#فارسی)

---

# English

The **`full`** profile in DockerLab is defined as a **Development Full Image** and is **not production-safe** (it includes `xdebug` and development tooling).

## Dynamic Manifest-Driven Definition

In `infrastructure/php/profiles/full.json`:

```json
{
  "name": "full",
  "include_all_supported": true,
  "development_profile": true,
  "production_safe": false,
  "extensions": []
}
```

With this design, whenever a new extension with `status: "supported"` is added to `manifests/extensions.json`:
- `resolve-profile.sh` and `build-profile.sh` automatically include it in `full` for every compatible PHP version.
- If an extension is incompatible with a given PHP version, it is **not silently skipped**; JSON output reports `incompatible_extensions` and text output prints an explicit warning.
- Image hashes and labels always reflect the actual list of installed extensions.

## Available Full Images

| Image | PHP Version | Optional/Dev Extensions | Composer | Production Safe? |
| --- | --- | --- | --- | --- |
| `dockerlab/php:8.3-full` | 8.3.38 | `imagick`, `redis`, `soap`, `xdebug` | 2.11.4 | No |
| `dockerlab/php:8.4-full` | 8.4.29 | `imagick`, `redis`, `soap`, `xdebug` | 2.11.4 | No |
| `dockerlab/php:8.5-full` | 8.5.14 | `imagick`, `redis`, `soap`, `xdebug` | 2.11.4 | No |

## Building & Verifying a Full Image

```bash
./scripts/build-profile.sh 8.3 full
./scripts/build-profile.sh 8.4 full
./scripts/build-profile.sh 8.5 full

# Verify inside a real container:
docker run --rm --entrypoint php dockerlab/php:8.5-full -v
docker run --rm --entrypoint php dockerlab/php:8.5-full -m
docker run --rm --entrypoint php dockerlab/php:8.5-full --ri redis
docker run --rm --entrypoint php dockerlab/php:8.5-full --ri imagick
docker run --rm --entrypoint php dockerlab/php:8.5-full --ri soap
docker run --rm --entrypoint php dockerlab/php:8.5-full --ri xdebug
docker run --rm --entrypoint composer dockerlab/php:8.5-full --version
docker run --rm --entrypoint php-fpm dockerlab/php:8.5-full -tt
```

---

<div dir="rtl" align="right">

# فارسی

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

</div>
