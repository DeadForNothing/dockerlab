# Changelog

[English](#english) | [فارسی](#فارسی)

---

# English

All notable changes to DockerLab are documented here (derived from actual Git release tags).

## `v2.2.0` (2026-12-25)
- Renamed project resource prefixes from `dl-` / `dl-edge-` / `dl_` to **`dlab-` / `dlab-edge-` / `dlab_`** via centralized constants in `cli/core/config.py` (`PROJECT_PREFIX`, `EDGE_NETWORK_PREFIX`, `VOLUME_PREFIX`) across `cli/`, all 6 `templates/*/compose.yml`, `.env.example`, adapter temp files, test scripts, and bilingual documentation. (Shared infrastructure prefixes `dockerlab-*` and `dockerlab_*` remain unchanged.)
- Preserved full backward compatibility for existing legacy `dl-` / `dl-edge-` / `dl_` projects: `dev sync` never silently rewrites an existing `COMPOSE_PROJECT_NAME=dl-<name>`, `resolve_edge_network_name()` honors legacy `dl-edge-<name>` networks, `remove_local_db_volume_safe()` safely manages both `dlab_*_db_data` and `dl_*_db_data`, and `dev clean` targets empty edge networks matching both `dlab-edge-*` and `dl-edge-*`.

## `v2.1.1` (2026-12-25)
- Improved `dev adopt <git-url>` to clone into a temporary staging directory under `~/.dockerlab/tmp/` (always cleaned up in `finally`), detect the stack, and move the source into the detected stack's `projects_dir` (falling back to `~/Projects/adopted/` only when undetected or unset).
- Added `.env.local` / `.env.dist` fallback copying (mode `0600`, after `.env.example`) in `templates/laravel/adapter.sh` with warnings when a fallback contains a pre-populated `APP_KEY` or when Laravel `>=11` uses legacy `CACHE_DRIVER` without `CACHE_STORE` (zero secret values printed, no automatic modification of custom app keys).
- Added optional profile-bound port declarations (`"profile": "<name>"` in `adapter.json`, e.g. `vite` in Laravel) so optional ports are reserved only when their profile is enabled and auto-allocated during `dev sync` / `dev restart` / `dev start` (backward-compatible with existing projects).
- Derived `domain: <name>.local` automatically for flat-schema `dockerlab.yml` templates during `dev create` and `dev adopt` whenever the value is empty or a `<stack>-app.local` placeholder (preserving explicit custom domains).

## `v2.1.0` (2026-12-25)
- Added `dev adopt <source>` (`cli/core/adopt.py`) to bring existing non-Dockerized local directories or Git URLs (`https://`, `http://`, `ssh://`, `git@`, `file://`) into DockerLab without custom images or polluting `.git`.
- Added backward-compatible `SOURCE_DIR` support across all 6 `templates/*/compose.yml`, `templates/*/adapter.sh`, and `cli/core/config.py:resolve_source_dir()` (existing v1/v2 projects keep defaulting to `./src`), integrated with `snapshot` `.git` metadata, `web switch` `.htaccess` checks, `service remove redis`, and `upgrade php` `composer.json` checks.
- Added data-driven `detect` scoring rules in all 6 `templates/*/adapter.json` (e.g., `laravel` outranks `node` for hybrid Laravel + Inertia/React/Vite repos) and read-only zero-secret JSON `inspect` hooks in all 6 `templates/*/adapter.sh`.
- Added strict allowlisted `--spec` / embedded `dockerlab.yml` & `.dockerlab.yml` parsing (`yaml.safe_load` only, zero script execution), mode-`0600` `.env` backup before first sync, safe `git clone --`, `--import-db` (`.sql`/`.sql.gz`), and explicit `--install-deps`.
- Added `dev guide adopt`, Bash/Zsh stack-aware & path completion for `dev adopt`, and updated bilingual EN/FA documentation.

## `v2.0.0` (2026-12-25)
- Added optional per-project `local-db` profiles (`infrastructure/db-profiles/local-mariadb.yml` and `local-postgres.yml`) via `dev create --db-version <tag>`, with automatic PostgreSQL mount path selection (`<=17` → `/var/lib/postgresql/data`, `>=18` → `/var/lib/postgresql`) and `db_mode: shared|local` tracking in `dockerlab.yml`, `archive-meta.json`, and snapshot metadata.
- Added `dev upgrade <project> php --version <8.x> [--force]` with pure-Python `composer.json` (`require.php` & `ext-*`) compatibility checks, live `PHP_MAJOR_MINOR` verification, and automatic rollback.
- Added image reference counting across `running`, `stopped`, `configured`, and `archived` projects in `dev clean` with `fail-safe` protection and explicit `--unused-images` flag.
- Added shared database upgrade & rollback guide (`documentation/operations/database-upgrade-guide.md`).
- Standardized bilingual EN/FA documentation across the repository (keeping `templates/*/guide.md` English-only for terminal output) and added `CONTRIBUTING.md`, `SECURITY.md`, and `CHANGELOG.md`.

## `v1.9.0`
- Added `infrastructure/image-policy.json` allowlist and `dev images tags <service> [--refresh]` with 24h local cache (`~/.dockerlab/cache/tags/`) and zero-HTTP `dev __complete` integration.
- Migrated WordPress and Laravel webservers to official pinned `nginx:*-alpine` and `httpd:*-alpine` images with read-only base config mounts.
- Added `--web-tag`, `dev web switch <project> <nginx|apache>`, and `dev upgrade <project> web --tag <tag>` with Config Test Gate, `.htaccess` parity warning, zero PHP restart, and automatic rollback.

## `v1.8.0`
- Added online database snapshots (`dev snapshot {create,list,restore,delete}`) for MariaDB and PostgreSQL with mode-`0600` storage, SHA-256 verification, and Git metadata.
- Added mid-project optional service management (`dev service {list,add,remove} redis`).
- Added `--app-version` support (data-driven via `adapter.json`) and `opcache.revalidate_freq = 0` dev override in WordPress/Laravel templates.

## `v1.7.0`
- Added grouped English `dev --help`, `dev help`, `dev --version`, and dynamic `dev guide` system.
- Added dependency-free Bash and Zsh tab completion powered by fast hidden `dev __complete` (zero Docker calls).

## `v1.6.0`
- Added optional shared PostgreSQL profile (`--profile postgres`), `--db mariadb|postgres|none` selection, Go and Rust adapters, and shared cache volume ownership initialization.

## `v1.5.0`
- Added modular `node` adapter on pinned `node:24.24.0-alpine` with optional `worker` profile.

## `v1.4.0`
- Added modular `python` adapter with local `./src/.venv` and optional `worker` profile.

## `v1.3.0`
- Added `dev php {list,enable,disable,check}` commands and short `dev clean` alias.

## `v1.2.0`
- Added modular `laravel` adapter with optional `vite`, `queue`, and `scheduler` profiles.

## `v1.1.1`
- Fixed multi-profile switching, teardown verification after `archive`/`delete`, and gzip database restore in `dev` CLI.

## `v1.1.0`
- Added multi-stack `dev` CLI MVP and `wordpress` adapter.

## `v1.0.0`
- Finalized DockerLab v1 modular WordPress infrastructure with canonical shared PHP images (`8.3`, `8.4`, `8.5`), independent Nginx/Apache, and shared MariaDB/Redis/phpMyAdmin services.

---

<div dir="rtl" align="right">

# فارسی

فهرست تغییرات کلیدی DockerLab بر اساس تگ‌های واقعی Git:

- **`v2.2.0`:** تغییر پیشوند نام‌گذاری منابع هر پروژه از `dl-` / `dl-edge-` / `dl_` به **`dlab-` / `dlab-edge-` / `dlab_`** با ثابت‌های متمرکز در `cli/core/config.py` در سراسر `cli/`، هر ۶ قالب و اسکریپت‌های تست (بدون تغییر در پیشوند سرویس‌های مشترک `dockerlab-*` / `dockerlab_*`)، همراه **سازگاری کامل عقب‌رو** برای پروژه‌های قدیمی (`dev sync` مقدار `COMPOSE_PROJECT_NAME=dl-<name>` را بی‌صدا بازنویسی نمی‌کند، `resolve_edge_network_name()` و `remove_local_db_volume_safe()` هر دو پیشوند جدید و legacy را پشتیبانی می‌کنند و `dev clean` شبکه‌های خالی `dlab-edge-*` و `dl-edge-*` را شناسایی می‌کند).
- **`v2.1.1`:** بهبود `dev adopt <git-url>` با کلون موقت در `~/.dockerlab/tmp/` (پاک‌سازی در `finally`) و انتقال سورس به `projects_dir` استک کشف‌شده، افزودن fallback ایمن `.env.local`/`.env.dist` (`0600`) در `templates/laravel/adapter.sh` همراه هشدار `APP_KEY` ازپیش‌پرشده و یادآوری `CACHE_STORE` برای Laravel `>=11` (بدون چاپ Secret و بدون تغییر کلیدهای کاربر)، تخصیص شرطی پورت‌های وابسته به پروفایل (`"profile"` در `adapter.json`، مثل `vite`) با تخصیص خودکار هنگام فعال‌سازی بعدی در `dev sync`/`dev restart`/`dev start`، و مشتق‌کردن خودکار `domain: <name>.local` از نام پروژه در قالب‌های تخت `dockerlab.yml` (با حفظ دامنه‌های سفارشی).
- **`v2.1.0`:** افزودن دستور `dev adopt <source>` (`cli/core/adopt.py`) برای آوردن پروژه‌های محلی یا مخازن Git بدون ایمیج اختصاصی و بدون آلوده‌کردن `.git`، پشتیبانی عقب‌سازگار از `SOURCE_DIR` در هر ۶ قالب و هسته CLI (`snapshot`, `web switch`, `service remove redis`, `upgrade php`)، قوانین داده‌محور `detect` و هوک فقط-خواندنی `inspect` (بدون نشت Secret)، اعتبارسنجی سخت‌گیرانه `--spec`/`.dockerlab.yml` (`yaml.safe_load` + لیست سفید)، بکاپ `0600` از `.env` اصلی پیش از اولین `sync`، ایمپورت اختیاری `--import-db` (`.sql`/`.sql.gz`)، راهنمای `dev guide adopt` و تکمیل خودکار Bash/Zsh.
- **`v2.0.0`:** افزودن پروفایل‌های ایزوله `local-db` با `--db-version` (مدیریت خودکار مسیر Volume در PostgreSQL `<=17` و `>=18`)، `dev upgrade <project> php --version <8.x>` با گارد `composer.json` و Rollback خودکار، شمارش ارجاع ایمیج در `dev clean` با حفاظت از پروژه‌های `archived` و `fail-safe`، راهنمای آپگرید سرویس‌های مشترک DB، استانداردسازی کامل مستندات دوزبانه EN/FA و افزودن `CONTRIBUTING.md`، `SECURITY.md` و `CHANGELOG.md`.
- **`v1.9.0`:** لیست سفید `image-policy.json`، دستور `dev images tags` با کش ۲۴ ساعته، mount فقط-خواندنی کانفیگ‌های وب‌سرور روی ایمیج‌های رسمی `nginx:*-alpine`/`httpd:*-alpine`، `--web-tag`، `dev web switch` و `dev upgrade web` با Config Test Gate و Rollback خودکار.
- **`v1.8.0`:** Snapshot آنلاین دیتابیس (`dev snapshot`) با مجوز `0600` و SHA-256، مدیریت ایمن Redis وسط پروژه (`dev service`)، `--app-version` و `opcache.revalidate_freq = 0`.
- **`v1.7.0`:** راهنمای انگلیسی `dev --help`/`dev help`/`dev guide` و Tab Completion بدون وابستگی برای Bash/Zsh.
- **`v1.6.0`:** پروفایل اختیاری PostgreSQL، انتخاب `--db mariadb|postgres|none`، آداپترهای `go` و `rust` و مدیریت مالکیت Volumeهای کش مشترک.
- **`v1.5.0`:** آداپتر `node` روی `node:24.24.0-alpine` همراه پروفایل `worker`.
- **`v1.4.0`:** آداپتر `python` با `./src/.venv` و پروفایل `worker`.
- **`v1.3.0`:** دستورات `dev php {list,enable,disable,check}` و alias کوتاه `dev clean`.
- **`v1.2.0`:** آداپتر `laravel` با پروفایل‌های اختیاری `vite`، `queue` و `scheduler`.
- **`v1.1.1`:** اصلاح سوییچ چندپروفایلی، راستی‌آزمایی teardown و restore فایل‌های `sql.gz`.
- **`v1.1.0`:** نسخه MVP چنداستکه `dev` CLI و آداپتر `wordpress`.
- **`v1.0.0`:** نهایی‌سازی زیرساخت پایه DockerLab v1 با ایمیج‌های مشترک PHP (`8.3`/`8.4`/`8.5`)، Nginx/Apache مستقل و سرویس‌های مشترک MariaDB/Redis/phpMyAdmin.

</div>
