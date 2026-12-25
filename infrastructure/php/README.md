# DockerLab PHP Runtime (`8.3`, `8.4`, `8.5`)

[English](#english) | [فارسی](#فارسی)

---

# English

Active architecture (**`v2.0.0`**): DockerLab maintains **three canonical shared PHP images** built from a single `Dockerfile`, `scripts/build.sh`, and `scripts/verify.sh`:
- `dockerlab/php:8.3`
- `dockerlab/php:8.4`
- `dockerlab/php:8.5`

Each image includes all core extensions (conditionally handling bundled `Zend OPcache` on PHP 8.5), `redis`, `imagick` (with WebP), `soap`, `xdebug` (default `XDEBUG_MODE=off`), and Composer. Projects switch versions safely via `dev upgrade <project> php --version <8.x>` (with `composer.json` checks and automatic rollback).

Legacy profile-based files were moved to `archive/legacy-php-profiles/`. The historical section below is preserved for reference.

---

<div dir="rtl" align="right">

# فارسی

معماری فعال (**`v2.0.0`**): در DockerLab فقط از **`Dockerfile`** واحد، **`scripts/build.sh`** و **`scripts/verify.sh`** استفاده می‌شود و **۳ Image رسمی مشترک** نگهداری می‌گردد:
- `dockerlab/php:8.3`
- `dockerlab/php:8.4`
- `dockerlab/php:8.5`

همه اکستنشن‌های Core (با بررسی شرطی `Zend OPcache` در PHP 8.5)، `redis`، `imagick` (با WebP)، `soap`، `xdebug` (پیش‌فرض خاموش `XDEBUG_MODE=off`) و Composer در همان ایمیج‌ها نصب هستند. برای تغییر نسخه یک پروژه از `dev upgrade <project> php --version <8.x>` (با گارد `composer.json` و Rollback خودکار) استفاده کنید.

فایل‌های قدیمی سیستم Profileمحور به `archive/legacy-php-profiles/` منتقل شده‌اند (بخش پایین صرفاً مرجع تاریخی سیستم قبلی است).

</div>

---

# (Historical Reference) DockerLab PHP Feature Profile System

A modular, manifest-driven Docker image builder and lifecycle manager for **PHP 8.3**, **PHP 8.4**, and **PHP 8.5** (`php:<version>-fpm-bookworm`).

Each PHP version has one shared **Base Image** containing core extensions, Composer, and managed PHP defaults. Optional and development extensions (`redis`, `imagick`, `soap`, `xdebug`) are layered onto version-specific **Profile Images** keyed by a deterministic content hash so duplicate extension combinations are never rebuilt.

> **Scope note:** This subsystem manages PHP runtimes only. Nginx, Apache, Redis server, databases, and application templates are configured separately and integrate by referencing the resolved image tag.

---

## Architecture

- **Single Base Dockerfile (`Dockerfile`)**: Builds `dockerlab/php:8.3-base`, `dockerlab/php:8.4-base`, and `dockerlab/php:8.5-base` using `ARG PHP_VERSION`.
- **Single Profile Dockerfile (`Dockerfile.profile`)**: Inherits from the matching version's base image (`FROM dockerlab/php:<version>-base`), dispatches modular extension installers from `manifests/extensions.json`, verifies no pre-existing extension regressed, tests `php-fpm -tt`, and records metadata labels.
- **One Image for FPM and CLI**: Default `CMD` is `php-fpm`; PHP-CLI runs from the same image via `--entrypoint php`.
- **Content-Hash Deduplication**: Every profile image gets an immutable canonical tag `dockerlab/php:<version>-p-<hash12>` derived from:
  - schema & manifest versions
  - PHP version
  - Base image manifest hash (`Dockerfile`, `config/*.ini`, `manifests/versions.json`, `manifests/core.json`)
  - Sorted, deduplicated extension list (including expanded `depends_on`)
  - Each selected extension's manifest entry and SHA-256 of its installer script
  - SHA-256 of `extensions/install.sh`, `extensions/_helpers.sh`, and `Dockerfile.profile`
- **Stale Image Detection**: Friendly tags (e.g. `dockerlab/php:8.5-redis`, `dockerlab/php:8.5-imagick-redis`, `dockerlab/php:8.3-wordpress`) point to the canonical image. If a manifest entry, installer script, or base definition changes, the computed hash changes and DockerLab detects the old image as `STALE` and rebuilds it.
- **Independent Redis Extension vs. Server**: Installing the `redis` PHP extension only adds PhpRedis client support; the Redis server container is managed independently.

---

## Directory Structure

```text
infrastructure/php/
├── Dockerfile                     # Shared base image Dockerfile
├── Dockerfile.profile             # Shared profile image Dockerfile
├── .dockerignore
├── config/
│   ├── php.ini                    # Active baseline config (90-dockerlab-base.ini)
│   ├── development.ini            # Development overrides (error display, OPcache reload)
│   └── production.ini             # Production overrides (errors hidden, tuned OPcache)
├── extensions/
│   ├── _helpers.sh                # Shared logging, apt tracking, PECL retry, verification
│   ├── install.sh                 # Registry-driven extension dispatcher + regression check
│   ├── redis.sh                   # PhpRedis PECL installer
│   ├── imagick.sh                 # ImageMagick PECL installer (preserves runtime libs)
│   ├── soap.sh                    # SOAP installer from bundled PHP source
│   └── xdebug.sh                  # Xdebug PECL installer (defaults to xdebug.mode=off)
├── manifests/
│   ├── versions.json              # Supported PHP versions & pinned Composer image version
│   ├── core.json                  # Core extensions installed in every base image
│   └── extensions.json            # Central optional & development extension registry
├── profiles/
│   ├── base.json                  # Core extensions only
│   ├── wordpress.json             # imagick
│   ├── redis.json                 # redis
│   ├── imagick.json               # imagick
│   ├── development.json           # redis, imagick, xdebug
│   └── full.json                  # redis, imagick, soap, xdebug
├── examples/
│   └── project-config.example.yaml
├── scripts/
│   ├── common.sh                  # Shared paths, hashing, YAML/JSON resolver
│   ├── build-base.sh              # Build/reuse one base image
│   ├── build-profile.sh           # Dynamic deduplicating profile builder
│   ├── build-all.sh               # Build all base images (optional --with-profiles)
│   ├── build-all-profiles.sh      # Build all standard profiles for all PHP versions
│   ├── resolve-profile.sh         # Resolve version/extensions/profile/YAML to image tag
│   ├── list-profiles.sh           # List profiles and local cache status per PHP version
│   ├── list-extensions.sh         # List core, optional, and development extensions
│   ├── inspect-image.sh           # Inspect metadata, labels, PHP, Composer, FPM
│   └── clean.sh                   # Safe interactive cleanup of DockerLab PHP images only
└── README.md
```

---

## Core Extensions (Every Base Image)

Installed single-threaded (`-j1`) in every base image:

`pdo_mysql`, `mysqli`, `mbstring`, `exif`, `pcntl`, `bcmath`, `gd` (FreeType + JPEG + WebP), `zip`, `intl`, `opcache` (bundled into core on PHP 8.5; compiled on 8.3/8.4).

Also included: **Composer** (copied from pinned `composer:2.11`), `git`, `curl`, `unzip`, `zip`, `ca-certificates`.

> Note: `$PHPIZE_DEPS` (`gcc`, `make`, `autoconf`, etc.) from the official `php:*-fpm-bookworm` image are intentionally kept in the base image so profile images can compile PECL/source extensions cleanly. Extension-specific `-dev` headers (`libmagickwand-dev`, `libxml2-dev`, `libfreetype6-dev`, etc.) are purged after compilation while runtime libraries are marked manual.

---

## Quick Start & Commands

Run from `infrastructure/php/`:

### Build Base Images

```bash
# Single version
./scripts/build-base.sh 8.3
./scripts/build-base.sh 8.4
./scripts/build-base.sh 8.5

# All supported base images
./scripts/build-all.sh

# All base images + all standard profiles
./scripts/build-all.sh --with-profiles

# Force rebuild (ignore valid cache)
./scripts/build-base.sh 8.4 --force
./scripts/build-base.sh 8.4 --no-cache
```

### Build Profiles (Dynamic & Named)

```bash
# Dynamic extension combinations (order-independent)
./scripts/build-profile.sh 8.5 redis imagick
./scripts/build-profile.sh 8.5 imagick redis   # Reuses exact same image!
./scripts/build-profile.sh 8.3 redis
./scripts/build-profile.sh 8.4                 # Resolves directly to dockerlab/php:8.4-base

# Named standard or custom profiles
./scripts/build-profile.sh 8.3 --profile wordpress
./scripts/build-profile.sh 8.5 --profile development
./scripts/build-profile.sh 8.4 --profile full

# Build all standard profiles across all supported PHP versions
./scripts/build-all-profiles.sh

# Resolve/build from a project YAML configuration
./scripts/resolve-profile.sh --config examples/project-config.example.yaml
./scripts/build-profile.sh --config examples/project-config.example.yaml

# Print only the resolved image tag (for automation/Compose)
IMG=$(./scripts/build-profile.sh --print-image 8.5 redis imagick)
```

### Discovery, Inspection & Cleanup

```bash
./scripts/list-extensions.sh
./scripts/list-profiles.sh
./scripts/inspect-image.sh 8.5 redis imagick
./scripts/inspect-image.sh --image dockerlab/php:8.4-base
./scripts/clean.sh --dry-run
./scripts/clean.sh --stale       # Only remove images not matching current manifests
./scripts/clean.sh               # Interactive removal of DockerLab PHP images only
```

---

## Using PHP-FPM and PHP-CLI from the Same Image

```bash
# PHP-FPM (default command)
docker run --rm dockerlab/php:8.5-redis

# Test PHP-FPM configuration
docker run --rm --entrypoint php-fpm dockerlab/php:8.5-redis -tt

# PHP CLI
docker run --rm --entrypoint php dockerlab/php:8.5-redis -v
docker run --rm --entrypoint php dockerlab/php:8.5-redis -m
docker run --rm --entrypoint php dockerlab/php:8.5-redis --ri redis

# Composer
docker run --rm --entrypoint composer dockerlab/php:8.5-redis --version
```

---

## Configuration Management

| File | Purpose |
| --- | --- |
| `config/php.ini` | Baked into base images as `/usr/local/etc/php/conf.d/90-dockerlab-base.ini` (safe defaults, `display_errors = Off`). |
| `config/development.ini` | Stored at `/etc/dockerlab/php/development.ini`; mount as `95-dockerlab-env.ini` for `display_errors = On` and immediate OPcache reload. |
| `config/production.ini` | Stored at `/etc/dockerlab/php/production.ini`; mount as `95-dockerlab-env.ini` for hidden errors and `opcache.validate_timestamps = 0`. |

### Docker Compose Example

```yaml
services:
  php:
    image: dockerlab/php:8.3-imagick-redis
    volumes:
      - ./src:/var/www/html
      # Choose environment config:
      - ~/DockerLab/infrastructure/php/config/development.ini:/usr/local/etc/php/conf.d/95-dockerlab-env.ini:ro
      # Optional project-specific override:
      - ./docker/php-override.ini:/usr/local/etc/php/conf.d/99-project.ini:ro
    # For Xdebug profiles (default xdebug.mode=off):
    environment:
      XDEBUG_MODE: "debug,develop"
```

---

## Custom Profiles & Project Configuration

Create a JSON file in `profiles/`, e.g. `profiles/woocommerce.json`:

```json
{
  "name": "woocommerce",
  "description": "WooCommerce runtime with Redis and Imagick",
  "extensions": [
    "redis",
    "imagick"
  ]
}
```

Build it for any supported PHP version:

```bash
./scripts/build-profile.sh 8.3 --profile woocommerce
```

Because image identity is based on PHP version and sorted extension composition (not the profile name), `dockerlab/php:8.3-woocommerce` and `dockerlab/php:8.3-imagick-redis` share the exact same image ID without rebuilding.

Project YAML config format (`examples/project-config.example.yaml`):

```yaml
project:
  name: my-site
  type: wordpress

php:
  version: "8.3"
  profile: custom
  extensions:
    - redis
    - imagick

webserver:
  type: nginx

services:
  database: true
  redis: true
  phpmyadmin: true
```

---

## Adding a New Extension

1. Create `extensions/<name>.sh` using helpers from `_helpers.sh` (`apt_install_runtime`, `apt_install_build_track`, `apt_purge_build`, `pecl_install_with_retry`, `verify_php_module`).
2. Ensure build-only `-dev` packages are purged via a `trap` and runtime libraries are marked manual.
3. Register the extension in `manifests/extensions.json` with:
   - `name`, `type` (`optional` | `development`), `description`
   - `installer`, `install_method`, pinned `version`, `version_source`
   - `system_dependencies` (`build` and `runtime`)
   - `enable_method`, `verification` (`module`, `php_check`)
   - `supported_php_versions`, `status`, `depends_on`
4. Make the script executable (`chmod +x extensions/<name>.sh`).
5. Build and test with `./scripts/build-profile.sh 8.4 <name>` and `./scripts/inspect-image.sh 8.4 <name>`.

No changes to `Dockerfile` or `Dockerfile.profile` are required.

---

## Adding a New PHP Version

1. Add the new entry under `"versions"` in `manifests/versions.json` (with `base_image`, `base_tag`, `status: "supported"`).
2. Add the new version to `supported_php_versions` for compatible entries in `manifests/core.json` and `manifests/extensions.json`.
3. Run `./scripts/build-base.sh <new_version>` and test profiles with `./scripts/build-profile.sh <new_version> redis imagick`.

---

## Deduplication & Invalidation Details

- **Deduplication**: `build-profile.sh 8.5 redis imagick` and `build-profile.sh 8.5 imagick redis` sort extensions to `imagick,redis`, producing the exact same `profile_hash` and canonical tag `dockerlab/php:8.5-p-<hash12>`.
- **Core skipping**: Passing a core extension (e.g. `gd`) to `build-profile.sh` logs a note and omits it from the optional layer because it is already in the base image.
- **Manifest/installer invalidation**: Modifying `manifests/extensions.json`, an extension's installer script, `install.sh`, `_helpers.sh`, `Dockerfile.profile`, or the base image definition changes the hash. Existing alias tags with a mismatched `org.dockerlab.profile.hash` are flagged `STALE` and rebuilt cleanly.

---

## Safe Cleanup

`./scripts/clean.sh`:

- Filters strictly by Docker labels `org.dockerlab.managed=true` and `org.dockerlab.component=php`.
- Inspects **all** containers (`docker ps -a`) and skips any image referenced by a running or stopped container.
- Supports `--stale` (remove only outdated images) and `--dry-run`.
- Prompts for confirmation unless `--yes` is passed.
- Never removes volumes, databases, or non-DockerLab images.

---

## Troubleshooting

- **WSL/Windows proxy warnings**: WSL NAT mode prints a warning if a localhost proxy is configured on Windows. Docker builds route through Docker Desktop's engine network independently; verify inside Docker with `docker run --rm --entrypoint curl dockerlab/php:8.5 -sI https://pecl.php.net/`.
- **PECL version/compile errors on newer PHP**: Confirm the pinned version in `manifests/extensions.json` supports the target PHP minor version on `pecl.php.net`. Run with `--no-cache` after updating the manifest.
- **Line endings (CRLF)**: Shell scripts must use LF endings for Linux containers. If edited on Windows, verify with `file scripts/*.sh` or convert with `sed -i 's/\r$//' scripts/*.sh extensions/*.sh`.
- **Stale image won't rebuild**: Check `./scripts/resolve-profile.sh <ver> <exts>` to compare expected vs. actual hashes, or pass `--force`.
