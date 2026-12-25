# DockerLab PHP Feature Profile System — Architecture

[English](#english) | [فارسی](#فارسی)

---

# English

## 1. Goals & Constraints

The DockerLab PHP Feature Profile System provides a single, maintainable, reproducible mechanism to build, reuse, inspect, and safely clean PHP Docker images across **PHP 8.3**, **PHP 8.4**, and **PHP 8.5**.

Key architectural invariants:

1. **One base image per PHP version** (`dockerlab/php:<version>-base`), built from a single parameterized `Dockerfile` using `php:<version>-fpm-bookworm`.
2. **One profile builder Dockerfile** (`Dockerfile.profile`) layered directly on top of the matching version's base image.
3. **One image serves both PHP-FPM and PHP-CLI** (`CMD ["php-fpm"]`, CLI via `--entrypoint php`).
4. **Content-addressed deduplication**: identical combinations of PHP version + base manifest + sorted extensions + extension definitions always map to the same canonical image `dockerlab/php:<version>-p-<hash12>`.
5. **Explicit staleness detection**: Docker image labels store full SHA-256 hashes (`org.dockerlab.manifest.hash`, `org.dockerlab.base.hash`, `org.dockerlab.profile.hash`). Tag existence alone never satisfies cache reuse.
6. **Zero side effects on other services**: Nginx, Apache, Redis server, MariaDB, and project templates are decoupled from this subsystem. The `redis` PHP extension (PhpRedis client) is independent of the Redis server service.

---

## 2. Layered Image Model

```text
php:<version>-fpm-bookworm  +  composer:2.11
          │
          ▼  (Dockerfile — core extensions + php.ini + Composer + build-dep purge)
dockerlab/php:<version>-base
  Labels:
    org.dockerlab.managed=true
    org.dockerlab.component=php
    org.dockerlab.role=base
    org.dockerlab.php.version=<version>
    org.dockerlab.manifest.hash=<sha256>
          │
          ▼  (Dockerfile.profile — extensions/install.sh + regression test + php-fpm -tt)
dockerlab/php:<version>-p-<hash12>   (immutable canonical tag)
  ├── dockerlab/php:<version>-<ext1>-<ext2>   (deterministic slug alias)
  └── dockerlab/php:<version>-<profile_name>  (named/custom profile alias)
  Labels:
    org.dockerlab.managed=true
    org.dockerlab.component=php
    org.dockerlab.role=profile
    org.dockerlab.php.version=<version>
    org.dockerlab.base.hash=<base_sha256>
    org.dockerlab.profile.hash=<profile_sha256>
    org.dockerlab.extensions=<sorted_csv>
```

### Why `$PHPIZE_DEPS` Stay in Base

Official `php:*-fpm-bookworm` images pre-install `$PHPIZE_DEPS` (`autoconf`, `dpkg-dev`, `file`, `g++`, `gcc`, `libc-dev`, `make`, `pkg-config`, `re2c`). Keeping them in `dockerlab/php:<version>-base` avoids reinstalling the entire toolchain on every profile layer, while extension-specific `-dev` headers (`libfreetype6-dev`, `libicu-dev`, `libjpeg62-turbo-dev`, `libonig-dev`, `libpng-dev`, `libwebp-dev`, `libzip-dev`, `libmagickwand-dev`, `libxml2-dev`) are tracked and purged immediately after compilation. Runtime shared libraries are marked `manual` via `apt-mark manual` so `apt-get autoremove` never strips them.

---

## 3. Hashing & Deduplication Algorithm

All resolution logic lives in `scripts/common.sh` (`resolve_spec_json`).

### Base Manifest Hash (`base_manifest_hash`)

SHA-256 of canonical JSON containing:

- `schema_version`
- `php_version`
- `versions[<php_version>]` metadata from `manifests/versions.json`
- `composer` config from `manifests/versions.json`
- `manifests/core.json`
- SHA-256 of `Dockerfile`
- SHA-256 of `config/php.ini`, `config/development.ini`, and `config/production.ini`

### Profile Hash (`profile_hash`)

SHA-256 of canonical JSON containing:

- `schema_version` & `manifest_version`
- `php_version`
- `base_manifest_hash` (changing base invalidates downstream profiles)
- `sorted_unique_extensions` (expanded with `depends_on`, deduplicated, sorted alphabetically, core extensions skipped)
- For each extension in `sorted_unique_extensions`:
  - Full JSON definition from `manifests/extensions.json`
  - SHA-256 of `extensions/<installer>`
- SHA-256 of `extensions/install.sh`, `extensions/_helpers.sh`, and `Dockerfile.profile`

The first 12 hex characters form the immutable tag suffix: `-p-<hash12>`.

### Reuse & Invalidation Rules

| Condition | Result |
| --- | --- |
| Canonical tag exists, `org.dockerlab.managed=true`, `base.hash` matches, `profile.hash` matches | **Reuse** immediately; update alias tags if needed |
| Profile has zero optional extensions | **Resolve directly** to `dockerlab/php:<version>-base` |
| Friendly alias exists with different `profile.hash` or `base.hash` | Flag alias as **`STALE`**, rebuild canonical image, re-point alias |
| Canonical tag missing | Build from valid base image (auto-building base if missing/stale) |
| `--force` or `--no-cache` | Force rebuild |

---

## 4. Extension Registry & Verification Contract

`manifests/extensions.json` defines the single source of truth for optional and development extensions:

- `redis` (`6.4.0`, PECL, PHP >= 7.4.0)
- `imagick` (`3.8.1`, PECL, PHP >= 5.6.0, includes PHP 8.5 build fixes)
- `soap` (`bundled`, `docker-php-ext-install -j1 soap`, tracks `libxml2-dev` / retains `libxml2`)
- `xdebug` (`3.5.3`, PECL, PHP 8.0.0–8.5.99, Zend extension with default `xdebug.mode = off`)

During every profile build, `extensions/install.sh`:

1. Parses `manifests/extensions.json` via PHP CLI (no Python required inside the image).
2. Validates compatibility with the running PHP `major.minor` version and expands `depends_on` (detecting circular dependencies).
3. Snapshots `php -m` **before** installing optional extensions.
4. Runs each installer single-threaded (`MAKEFLAGS="-j1"` / `-j1`) with PECL retries and an answers file (preventing `SIGPIPE` under `set -o pipefail`).
5. Executes each extension's functional `php_check` (e.g. `Imagick` instantiates and renders PNG after purging `libmagickwand-dev`).
6. Compares `php -m` **after** installation and aborts if any pre-existing module disappeared.
7. Runs `php-fpm -tt` to ensure FPM configuration remains valid.

---

## 5. Configuration Separation

- `config/php.ini` is active inside base images at `/usr/local/etc/php/conf.d/90-dockerlab-base.ini` (`display_errors = Off`).
- `config/development.ini` and `config/production.ini` are stored inside `/etc/dockerlab/php/` and intended to be mounted as `/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro` per environment.
- Individual projects mount overrides at `/usr/local/etc/php/conf.d/99-project.ini:ro`.
- `production.ini` avoids removed/deprecated PHP 8.4/8.5 directives (e.g., no `opcache.fast_shutdown`, no `E_STRICT`).

---

## 6. Project Config Resolution (Future Integration Hook)

`scripts/resolve-profile.sh --config <project.yaml>` parses standard project YAML configs (via PyYAML when present, with a minimal built-in stdlib YAML parser fallback) and returns the exact image tag, hash, and cache status. Future Nginx, Apache, Laravel, WordPress templates, and a unified `dev` CLI can call:

```bash
PHP_IMAGE="$(./infrastructure/php/scripts/build-profile.sh --print-image --config /path/to/project.yaml)"
```

---

## 7. WSL / Windows Considerations

- Project files live inside WSL (`Ubuntu-24.04`) at `~/DockerLab/infrastructure/php`.
- All scripts, Dockerfiles, manifests, and configs must use LF line endings and executable bits on `.sh` files.
- Scripts use only standard `bash`, `docker`, and `python3` (no `jq` dependency).

---

## 8. Safety Guarantees

- `clean.sh` strictly matches `label=org.dockerlab.managed=true` and `label=org.dockerlab.component=php`.
- Active AND stopped containers are checked (`docker ps -a`) before removing any image ID.
- Unmanaged images, volumes, and databases are never modified or removed.

---

## 9. Verification Summary (2026-12-25)

| Target | PHP Version | Composer | Key Extensions Tested | FPM `-tt` | Status |
| --- | --- | --- | --- | --- | --- |
| `dockerlab/php:8.3-base` | 8.3.38 | 2.11.4 | All 10 core | Pass | Pass |
| `dockerlab/php:8.4-base` | 8.4.29 | 2.11.4 | All 10 core | Pass | Pass |
| `dockerlab/php:8.5-base` | 8.5.14 | 2.11.4 | All 10 core | Pass | Pass |
| `dockerlab/php:8.3-redis` | 8.3.38 | 2.11.4 | core + `redis 6.4.0` | Pass | Pass |
| `dockerlab/php:8.3-imagick` (`8.3-wordpress`) | 8.3.38 | 2.11.4 | core + `imagick 3.8.1` (PNG render) | Pass | Pass |
| `dockerlab/php:8.3-imagick-redis` | 8.3.38 | 2.11.4 | core + `redis` + `imagick` | Pass | Pass |
| `dockerlab/php:8.3-full` | 8.3.38 | 2.11.4 | core + `redis` + `imagick` + `soap` + `xdebug 3.5.3` | Pass | Pass |
| `dockerlab/php:8.4-redis` | 8.4.29 | 2.11.4 | core + `redis 6.4.0` | Pass | Pass |
| `dockerlab/php:8.4-imagick` (`8.4-wordpress`) | 8.4.29 | 2.11.4 | core + `imagick 3.8.1` (PNG render) | Pass | Pass |
| `dockerlab/php:8.4-imagick-redis` | 8.4.29 | 2.11.4 | core + `redis` + `imagick` | Pass | Pass |
| `dockerlab/php:8.4-full` | 8.4.29 | 2.11.4 | core + `redis` + `imagick` + `soap` + `xdebug 3.5.3` | Pass | Pass |
| `dockerlab/php:8.5-redis` | 8.5.14 | 2.11.4 | core + `redis 6.4.0` | Pass | Pass |
| `dockerlab/php:8.5-imagick` (`8.5-wordpress`) | 8.5.14 | 2.11.4 | core + `imagick 3.8.1` (PNG render) | Pass | Pass |
| `dockerlab/php:8.5-imagick-redis` | 8.5.14 | 2.11.4 | core + `redis` + `imagick` | Pass | Pass |
| `dockerlab/php:8.5-full` | 8.5.14 | 2.11.4 | core + `redis` + `imagick` + `soap` + `xdebug 3.5.3` | Pass | Pass |

Also verified:
- **Order-independent deduplication**: `build-profile.sh 8.5 redis imagick` and `build-profile.sh 8.5 imagick redis` produced hash `2fcab329548d` and reused the same image ID.
- **Named/custom profile deduplication**: `wordpress` reused `imagick` on all three PHP versions; temporary custom profile `woocommerce` (`redis`, `imagick`) reused `dockerlab/php:8.3-imagick-redis`.
- **Base resolution**: `build-profile.sh 8.4` resolved directly to `dockerlab/php:8.4-base` (`reused-base`).
- **Project YAML resolution**: `examples/project-config.example.yaml` resolved to `dockerlab/php:8.3-imagick-redis` (`valid`).
- **Manifest invalidation**: modifying `manifests/extensions.json` changed `8.5-redis` hash `86f95f9ade92 -> d2ab12f12b7d` and flagged the existing alias `stale`; restoring returned it to `valid`.
- **Config overrides**: base default `display_errors` off, `development.ini` on (`1`), `production.ini` off.
- **Inspect & clean**: `inspect-image.sh 8.5 redis imagick` reported `Hash Check: MATCH (2fcab329548d)`; `clean.sh --dry-run` matched only DockerLab-managed PHP images (no unmanaged images, volumes, or databases).
- **Note**: The `development` profile (`redis`, `imagick`, `xdebug`) was not pre-built separately because all three extensions were built and tested via `full`; run `./scripts/build-all-profiles.sh` whenever you want `development` pre-tagged too.

---

<div dir="rtl" align="right">

# فارسی

## خلاصه معماری PHP Feature Profile System

این سند مرجع معماری تاریخی **سیستم Profileمحور PHP** در مسیر `~/DockerLab/infrastructure/php` برای نسخه‌های **PHP 8.3**، **PHP 8.4** و **PHP 8.5** است:

- **اصول کلیدی:** یک Base Image به ازای هر نسخه PHP (`dockerlab/php:<version>-base` از `php:<version>-fpm-bookworm` + `composer:2.11`)، یک `Dockerfile.profile` لایه‌بندی‌شده روی آن، یک Image مشترک برای PHP-FPM و PHP-CLI (`--entrypoint php`)، Deduplication مبتنی بر محتوا (`dockerlab/php:<version>-p-<hash12>`) و تشخیص صریح `STALE` از طریق Labelهای `org.dockerlab.manifest.hash`، `org.dockerlab.base.hash` و `org.dockerlab.profile.hash`.
- **`$PHPIZE_DEPS`:** در Base باقی می‌ماند تا از نصب مجدد ابزارهای کامپایل در هر لایه Profile جلوگیری شود، اما Headerهای `-dev` اختصاصی پس از نصب حذف و کتابخانه‌های Runtime با `apt-mark manual` محافظت می‌شوند.
- **الگوریتم Hash (`scripts/common.sh` — `resolve_spec_json`):** `base_manifest_hash` از نسخه‌ها، Composer، `core.json`، `Dockerfile` و فایل‌های `config/*.ini` محاسبه می‌شود. `profile_hash` شامل `base_manifest_hash`، آرایه مرتب و یکتای Extensionها، تعریف آن‌ها در `manifests/extensions.json`، هش اسکریپت‌های `extensions/*.sh` و `Dockerfile.profile` است.
- **Registry و تست خودکار:** `redis 6.4.0`، `imagick 3.8.1`، `soap (bundled)` و `xdebug 3.5.3` (پیش‌فرض `xdebug.mode = off`). اسکریپت `extensions/install.sh` پیش و پس از نصب، خروجی `php -m` را مقایسه می‌کند، `php_check` واقعی هر افزونه را اجرا می‌کند و `php-fpm -tt` را می‌آزماید.
- **جداسازی تنظیمات:** `config/php.ini` به‌عنوان `90-dockerlab-base.ini` فعال است (`display_errors = Off`)؛ `development.ini` و `production.ini` در `/etc/dockerlab/php/` نگهداری می‌شوند تا به‌صورت `:ro` روی `95-dockerlab-env.ini` Mount شوند و Override پروژه روی `99-project.ini` قرار گیرد.
- **Resolve از YAML و ایمنی:** `scripts/resolve-profile.sh --config <project.yaml>` و `build-profile.sh --print-image --config <project.yaml>` قرارداد اتصال آینده به CLI هستند. `clean.sh` فقط Imageهای دارای `org.dockerlab.managed=true` و `org.dockerlab.component=php` را بررسی و پیش از حذف، `docker ps -a` را چک می‌کند.
- **خلاصه راستی‌آزمایی (`2026-12-25`):** تمامی ۱۵ هدف `base`، `redis`، `imagick`/`wordpress`، `imagick-redis` و `full` روی PHP `8.3.38`، `8.4.29` و `8.5.14` با Composer `2.11.4` و `php-fpm -tt` موفق بودند. Deduplication مستقل از ترتیب (`2fcab329548d`)، بی‌اعتبارسازی Manifest (`86f95f9ade92 -> d2ab12f12b7d`)، Resolve از `examples/project-config.example.yaml` و ایمنی `clean.sh --dry-run` همگی تأیید شدند.

*(متن کامل انگلیسی شامل تمامی جداول و جزییات دقیق در بخش بالا قرار دارد.)*

</div>
