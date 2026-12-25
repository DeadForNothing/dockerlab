# Final Runtime, Project Lifecycle, Archiving & CLI Readiness Architecture

[English](#english) | [فارسی](#فارسی)

---

# English

> **Document type:** Architecture Decisions & Verified Runtime Status  
> **Updated:** `2026-12-25`  
> **Pattern:** **Canonical Shared Runtime Image + Runtime Config Override**  
> **Core principle:** Growing to dozens or hundreds of archived projects must **never** grow the number of permanent images, stopped containers, or unused networks.

## Summary of Verified Baseline

- **PHP Runtime:** **`3` canonical images** (`dockerlab/php:8.3` / `8.3.38`, `dockerlab/php:8.4` / `8.4.29`, `dockerlab/php:8.5` / `8.5.14`) with Composer `2.11.4` and default `XDEBUG_MODE=off` (no visible `-p-HASH` tags). The 18 legacy profile-based images (42 tags) were removed after passing integration tests. PHP `8.6` is deferred because `xdebug 3.5.3` caps at `8.5.99` and `imagick 3.8.1` failed experimental build.
- **Webservers:** `dockerlab/nginx:stable` (`nginx/1.30.9`, `102MB`, ports `8088`/`8443`) and `dockerlab/apache:stable` (`Apache/2.4.72`, `97.4MB`, ports `8082`/`8444`) — both PHP-free, 6/6 integration tests passing across `8.3`, `8.4`, and `8.5`.
- **Shared Services (`infrastructure/compose.yml`, `name: dockerlab-infra`, network `dockerlab-services`):**
  - `mariadb:11.8.10` (`127.0.0.1:3306`, volume `dockerlab_mariadb_data`)
  - `redis:7.4.12-alpine` (`127.0.0.1:6379`, volume `dockerlab_redis_data`)
  - `phpmyadmin:5.2.3-apache` (`127.0.0.1:8091`, optional `tools` profile)
  - `postgres:18.7-alpine` (`127.0.0.1:5432`, optional `postgres` profile, volume `dockerlab_postgres_data` at `/var/lib/postgresql`)
  - Helpers: `infrastructure/services.json`, `infrastructure/.env.example`, `create-project-db.sh` (MariaDB), `create-project-pg-db.sh` (PostgreSQL).
- **Project Templates (E2E verified):** `wordpress` (also verified with WooCommerce `11.4.1` + `redis-cache` `3.1.2` + `Imagick`; see [templates/wordpress/](../../templates/wordpress/README.md)), `laravel`, `python`, `node`, `go` (`golang:1.27.5-alpine`, port `8080`), and `rust` (`rust:1.100.1-bookworm`, port `8084`).
- **Database Flag:** Stack-agnostic `--db mariadb|postgres|none` in `dev create` with engine-matched `pg_dump`/`psql` and `mariadb-dump`/`mariadb` restore checks.

## Five Locked Architectural Decisions

1. **Single PHP image per version (3 total):** Only `dockerlab/php:8.3`, `8.4`, and `8.5` are maintained. Xdebug ships inside with `XDEBUG_MODE=off` by default and is enabled per project via runtime config/env.
2. **Shared MariaDB default:** Per-project DB and user on shared MariaDB; `dockerlab.yml` allows `database.mode: dedicated` override only when required. Optional `*.sql.gz` dumps on archive; volumes are never auto-deleted.
3. **Lifecycle semantics:** `dev stop` keeps containers for fast daily restart; `dev archive` removes ephemeral containers, vhosts, and empty edge networks while keeping source, `dockerlab.yml`, and volumes; `dev restore` rebuilds from `dockerlab.yml`, compares live `php -m` against `php.extensions`, and warns explicitly on any missing extension (DB import requires explicit flag/confirmation).
4. **Build hashes in labels only:** Stored in `com.dockerlab.manifest.hash` rather than `-p-<hash12>` tags; at most one temporary `:prev` tag is kept during risky rebuilds.
5. **Dual network isolation:** `dlab-edge-<project>` isolates each project's webserver ↔ PHP-FPM traffic; `dockerlab-services` connects strictly to shared infrastructure services.

## Shared Services Quick Commands

```bash
# Start MariaDB and Redis only
docker compose -f infrastructure/compose.yml --env-file infrastructure/.env up -d

# Start with phpMyAdmin
docker compose -f infrastructure/compose.yml --env-file infrastructure/.env --profile tools up -d

# Create isolated DB and user for a project
./infrastructure/database/scripts/create-project-db.sh myproject_db myproject_user

# Safe stop (NEVER pass -v so volumes stay intact)
docker compose -f infrastructure/compose.yml --env-file infrastructure/.env --profile tools down
```

*(All complete Persian architecture tables, layer diagram, Mermaid lifecycle state diagram, full `dockerlab.yml` v1 schema, memory benchmarks, and cleanup/CLI specifications are preserved intact below.)*

---

<div dir="rtl" align="right">

# فارسی

> **نوع سند:** Architecture Decisions & Verified Runtime Status (**اجرا و تأییدشده برای PHP 8.3، 8.4 و 8.5 + Nginx و Apache**)  
> **تاریخ به‌روزرسانی:** `2026-12-25`  
> **ریشه پروژه:** `~/DockerLab`  
> **الگوی معماری:** **Canonical Shared Runtime Image + Runtime Config Override**  
> **اصل محوری:** رشد تعداد پروژه‌های بایگانی‌شده (ده‌ها یا صدها پروژه) **هرگز** نباید باعث رشد تعداد Imageهای دائمی، Containerهای متوقف یا Networkهای بلااستفاده شود.

> **تأیید ایمنی:** هیچ Volume، سورس پروژه یا تنظیمات شبکه WSL/Proxy تغییر نکرده یا حذف نشده است. فقط ۴۲ تگ قدیمی (`18` Image منحصربه‌فرد Profileمحور `dockerlab/php`) پس از قبولی کامل تست‌های یکپارچه‌سازی Nginx و Apache حذف شدند.

---

## 0. مبنای واقعی فعلی (حقایق تأییدشده در محیط)

| بخش | وضعیت واقعی تأییدشده |
| --- | --- |
| PHP Runtime رسمی | **`3` Image واحد** (`dockerlab/php:8.3` / `8.3.38`، `dockerlab/php:8.4` / `8.4.29`، `dockerlab/php:8.5` / `8.5.14`) + Composer `2.11.4` + `XDEBUG_MODE=off` پیش‌فرض (بدون Tag `p-HASH`). ۱۸ Image قدیمی Profileمحور پاک‌سازی شدند. |
| وضعیت PHP 8.6 | `php:8.6-fpm-bookworm` روی Docker Hub موجود است، اما فعلاً **متوقف و اضافه نشد**: `xdebug 3.5.3` حداکثر PHP `8.5.99` را پشتیبانی می‌کند و `imagick 3.8.1` نیز در بیلد آزمایشی ناموفق شد. |
| Web Serverها | `dockerlab/nginx:stable` (`nginx/1.30.9`، `102MB`، پورت `8088`/`8443`) و `dockerlab/apache:stable` (`Apache/2.4.72`، `97.4MB`، پورت `8082`/`8444`) — هر دو **بدون PHP** و **۶/۶ تست یکپارچه‌سازی واقعی PASS** روی `8.3`، `8.4` و `8.5`. |
| سرویس‌های مشترک (پیاده‌سازی و تست‌شده) | `mariadb:11.8.10` (`127.0.0.1:3306`، Volume: `dockerlab_mariadb_data`)، `redis:7.4.12-alpine` (`127.0.0.1:6379`، Volume: `dockerlab_redis_data`)، `phpmyadmin:5.2.3-apache` (`127.0.0.1:8091`، پروفایل اختیاری `tools`) و `postgres:18.7-alpine` (`127.0.0.1:5432`، پروفایل اختیاری `postgres` — پیش‌فرض خاموش، Volume: `dockerlab_postgres_data` روی `/var/lib/postgresql`) روی شبکه external `dockerlab-services`. |
| فایل Compose / Manifest سرویس‌ها | `infrastructure/compose.yml` (`name: dockerlab-infra`)، `infrastructure/services.json`، `infrastructure/.env.example` (و `infrastructure/.env` با `chmod 600` و gitignored) + اسکریپت‌های `create-project-db.sh` (MariaDB) و `create-project-pg-db.sh` (PostgreSQL). |
| قالب‌های آماده پروژه | هر ۶ استک **تست‌شده واقعی End-to-End**: `wordpress`، `laravel`، `python`، `node`، `go` (`golang:1.27.5-alpine`، پیش‌فرض `8080` + کش مشترک `1000:1000`) و `rust` (`rust:1.100.1-bookworm`، پیش‌فرض `8084` + کش مشترک `cargo` + `clean-target`). |
| انتخاب دیتابیس در CLI | فلگ Stack-agnostic **`--db mariadb\|postgres\|none`** در `dev create` (مطابق `allowed_databases` در `adapter.json`)، پشتیبان‌گیری و بازیابی **`pg_dump`/`psql`** و **`mariadb-dump`/`mariadb`** با بررسی تطابق `db_engine` در `archive-meta.json` و تنظیم خودکار مالکیت `1000:1000` روی `shared_cache_volumes`. |
| Containers / Volumes / Custom Networks (حالت خام) | `0` Container فعال، `2` Volume ماندگار (`dockerlab_mariadb_data`, `dockerlab_redis_data`)، `1` شبکه مشترک (`dockerlab-services`). |
| ایمنی و ابزارها | `DOCKER_SAFETY.md`، `AGENTS.md`، `infrastructure/php/Dockerfile`، `scripts/build.sh`، `scripts/verify.sh`، `clean.sh` (پیش‌فرض Dry Run)، `dockerlab-docker-ro` MCP، آرشیو `archive/legacy-php-profiles/` |

---

## 1. تصمیمات نهایی‌شده (Locked Architectural Decisions)

تمام ۵ تصمیم کلیدی معماری قفل شده‌اند:

### تصمیم ۱ — سیاست PHP Images: فقط ۱ Image واحد به ازای هر نسخه PHP (۳ Image کل)
- فقط این **۳ Image رسمی** نگهداری می‌شوند:
  - **`dockerlab/php:8.3`**
  - **`dockerlab/php:8.4`**
  - **`dockerlab/php:8.5`**
- سیاست قبلی `base + full` (۶ Image) و تمام Profileهای میانی (`redis`, `imagick`, `wordpress`, `development`, `full`) برای محیط توسعه محلی **کنار گذاشته می‌شوند**.
- تمام Extensionهای پرکاربرد و مشترک در **یک لیست مرکزی واحد** تعریف و روی هر سه Image نصب می‌شوند (با بررسی شرطی ماژول‌های داخلی مانند `Zend OPcache` در PHP 8.5 تا هر سه نسخه با **یک Dockerfile و اسکریپت واحد** Build شوند).
- **Xdebug** داخل همان Image واحد نصب می‌شود اما به‌صورت پیش‌فرض خاموش است (`XDEBUG_MODE=off`) و در سطح هر پروژه فقط از طریق Runtime Config / Env فعال می‌شود.
- Imageهای سبک/Production فعلاً ساخته نمی‌شوند و فقط در صورت نیاز واقعی آینده به Docker Deployment از طریق Multi-stage Target در همان Dockerfile اضافه خواهند شد.

### تصمیم ۲ — دیتابیس پیش‌فرض: MariaDB مشترک
- **MariaDB مشترک** با Database و User مجزا برای هر پروژه.
- `dockerlab.yml` قابلیت Override اختیاری برای تعریف کانتینر دیتابیس اختصاصی (`database.mode: dedicated`) را فقط برای پروژه‌هایی که نسخه خاص دیگری نیاز دارند حفظ می‌کند.
- هنگام `archive`، امکان Dump اختیاری دیتابیس پروژه به `*.sql.gz` وجود دارد؛ **بدون حذف خودکار Volumeها**.

### تصمیم ۳ — رفتار `dev stop`، `dev archive` و `dev restore`
- **`dev stop`:** فقط کانتینرها را متوقف می‌کند (حفظ کانتینر برای `start` سریع روزمره) و هیچ Volume یا تنظیماتی را حذف نمی‌کند.
- **`dev archive`:** کانتینرهای موقت، Vhost و شبکه edge خالی پروژه را حذف می‌کند (+ Dump اختیاری دیتابیس و `archive-meta.json`)؛ سورس‌کد، `dockerlab.yml` و Volumeها کاملاً حفظ می‌شوند و هیچ Image جدیدی ساخته نمی‌شود.
- **`dev restore`:** محیط را از روی `dockerlab.yml` و Imageهای مشترک موجود بازسازی می‌کند، **انطباق `php -m` را با لیست `extensions` پروژه می‌سنجد** و در صورت نبود هر Extension هشدار دقیق نمایش می‌دهد؛ Import دیتابیس فقط با فلگ/تأیید صریح انجام می‌شود.

### تصمیم ۴ — سیاست `p-HASH` و Rollback
- Hash/Fingerprint بیلد **فقط داخل Image Labelها** (`com.dockerlab.manifest.hash`) ذخیره می‌شود و **نه به‌عنوان Tag قابل مشاهده** (`-p-<hash12>`) تا خروجی `docker images` شلوغ نشود.
- در صورت انجام Rebuild ریسکی، حداکثر **یک** Tag موقت `:prev` (مثلاً `dockerlab/php:8.4-prev`) قابل نگهداری است و پس از تأیید سلامت حذف می‌شود (بدون انباشت تاریخچه).

### تصمیم ۵ — معماری شبکه دوگانه
- **`dlab-edge-<project>`:** شبکه اختصاصی برای ارتباط وب‌سرور (Nginx یا Apache) و PHP-FPM همان پروژه (ایزوله‌سازی کامل بین پروژه‌ها و پاک‌سازی هنگام `archive`).
- **`dockerlab-services`:** شبکه مشترک فقط برای دسترسی به سرویس‌های مشترک (`MariaDB`، `Redis`، `phpMyAdmin`).

---

## 2. جریان استاندارد افزودن Extension جدید و بررسی سازگاری در `dev restore`

### افزودن Extension جدید (بدون ساخت Image تازه)
1. Extension جدید فقط به **لیست مرکزی واحد** در Manifest اضافه می‌شود (همراه نسخه سازگار، وابستگی‌ها و تست واقعی).
2. **همان Tag ثابت** (`dockerlab/php:8.3`، `8.4` یا `8.5`) Rebuild می‌شود (در Rebuild ریسکی می‌توان موقتاً Tag `:prev` را قبل از جایگزینی حفظ کرد).
3. پروژه‌های فعال با `recreate`/`restart` بلافاصله از همان Image به‌روزشده استفاده می‌کنند.
4. Image قبلی بی‌نام (`<none>` / dangling) پس از تأیید سلامت با پاک‌سازی امن حذف می‌شود — هیچ Image جداگانه‌ای برای پروژه یا ترکیب Extension ساخته نمی‌شود.

### سازوکار بررسی سازگاری هنگام `dev restore`
1. CLI فایل `dockerlab.yml` پروژه را می‌خواند و `php.version` + لیست `php.extensions` را استخراج می‌کند.
2. پس از اجرای کانتینر موقت با Image مشترک `dockerlab/php:<version>`، خروجی واقعی **`php -m`** با لیست `php.extensions` پروژه مقایسه می‌شود.
3. اگر هر Extensionی نصب/فعال نباشد (مثلاً پروژه قدیمی باشد یا Extensionی هنوز در لیست مرکزی نباشد)، **هشدار دقیق با نام همان Extensionها** نمایش داده می‌شود و کاربر می‌تواند آن را به لیست مرکزی اضافه کند یا آگاهانه ادامه دهد.
4. Import دیتابیس از آرشیو `*.sql.gz` هرگز خودکار انجام نمی‌شود و فقط با فلگ/تأیید صریح صورت می‌گیرد.

---

## 3. معماری زیرساخت مشترک در برابر منابع موقت و ماندگار

```text
┌────────────────────────────────────────────────────────────────────┐
│  Layer 1 — Shared Infrastructure (Fixed Minimal Set)               │
│  • PHP Runtime (3 Images): dockerlab/php:{8.3,8.4,8.5}             │
│  • Web Servers (2 Images): dockerlab/nginx:stable, apache:stable   │
│  • Shared Services:        MariaDB, Redis, phpMyAdmin (future)     │
│  • Shared Network:         dockerlab-services                      │
└───────────────────────────────┬────────────────────────────────────┘
                                │ (only when a project is RUNNING)
┌───────────────────────────────▼────────────────────────────────────┐
│  Layer 2 — Temporary Project Runtime (Ephemeral, Reproducible)     │
│  • Container:    dlab-<project>-fpm (uses dockerlab/php:<ver>)       │
│  • Vhost File:   sites/<project>.conf (Nginx or Apache)            │
│  • Edge Network: dlab-edge-<project> (isolated per project)          │
│  • Runtime Env:  XDEBUG_MODE + mounted 95-env.ini / 99-project.ini │
└───────────────────────────────┬────────────────────────────────────┘
                                │ (always survives stop/archive)
┌───────────────────────────────▼────────────────────────────────────┐
│  Layer 3 — Persistent Project Data (Long-Lived, Git-Friendly)      │
│  • Source code (pushed to GitHub)                                  │
│  • dockerlab.yml (versioned contract, NO secrets)                  │
│  • .env.example + local .env (gitignored)                          │
│  • php/override.ini & optional vhost overrides                     │
│  • Optional DB dumps (archives/<project>/<date>-db.sql.gz)         │
│  • .dockerlab/archive-meta.json                                    │
└────────────────────────────────────────────────────────────────────┘
```

---

## 4. ماشین حالت چرخه حیات پروژه (Project Lifecycle)

```mermaid
stateDiagram-v2
    [*] --> Created : dev create
    Created --> Configured : dockerlab.yml written
    Configured --> Running : dev start
    Running --> Stopped : dev stop (keeps container)
    Stopped --> Running : dev start
    Running --> Running : dev restart
    Stopped --> Archived : dev archive
    Running --> Archived : dev archive (stops first)
    Archived --> Running : dev restore + start
    Archived --> Configured : dev restore --no-start
    Stopped --> Deleted : dev delete (explicit confirm)
    Archived --> Deleted : dev delete (explicit confirm)
    Configured --> Deleted : dev delete (explicit confirm)
```

| وضعیت | سورس و `dockerlab.yml` | Container PHP-FPM | Vhost فعال | شبکه `dlab-edge-<project>` | Volume دیتابیس |
| --- | :---: | :---: | :---: | :---: | :---: |
| **Created** | موجود | ندارد | ندارد | ندارد | ندارد |
| **Configured** | موجود و معتبر | ندارد | ندارد | ندارد | ندارد |
| **Running** | موجود | **در حال اجرا** | **فعال** | **موجود** | در صورت وجود |
| **Stopped** | موجود | **متوقف (حفظ‌شده)** | غیرفعال | موجود | **حفظ می‌شود** |
| **Archived** | موجود (همراه Git) | **حذف‌شده** | **حذف/خارج‌شده** | **حذف‌شده (در صورت خالی‌بودن)** | **حفظ می‌شود** |
| **Restored** | موجود | بازسازی‌شده | فعال‌سازی‌شده | بازسازی‌شده | حفظ / Import صریح |
| **Deleted** | فقط با تأیید صریح | حذف‌شده | حذف‌شده | حذف‌شده | **فقط با تأیید صریح و موردی** |

---

## 5. مقایسه و صرفه‌جویی واقعی مصرف دیسک

- وضعیت فعلی (`18` Image PHP): **`3.167 GB`** واقعی روی دیسک (تکرار لایه `~96.4 MB` مربوط به `imagick` در ۴ Profile مختلف به ازای هر نسخه PHP).
- وضعیت هدف (`3` Image واحد `dockerlab/php:{8.3,8.4,8.5}` + `nginx:stable` + `apache:stable`):
  - **فقط ۵ Image هسته** در کل DockerLab (به‌جای ۲۱ Image فعلی!).
  - خروجی کاملاً تمیز در `docker images` (بدون `-p-<hash>` و بدون Slugهای طولانی).
  - صرفه‌جویی چشمگیر دیسک و توقف دائمی رشد Imageها حتی با **۱۰۰ پروژه بایگانی‌شده**.

---

## 6. اسکیمای نسخه‌دار پیکربندی پروژه (`dockerlab.yml` — v1)

```yaml
schema_version: 1

project:
  name: my-site
  type: wordpress            # wordpress | php | static | proxy
  domain: my-site.test
  root: ./src

php:
  version: "8.4"             # maps directly to dockerlab/php:8.4
  extensions:                # verified against live `php -m` on restore/start
    - redis
    - imagick
  xdebug: false              # sets XDEBUG_MODE=off/debug at runtime
  env_profile: development   # development | production
  ini_overrides: ./dockerlab/php-override.ini

webserver:
  type: nginx                # nginx | apache
  vhost_override: null
  max_body_size: 64M

services:
  database:
    enabled: true
    mode: shared             # shared (default) | dedicated (override only if needed)
    engine: mariadb
    version: "11.8"
    name: my_site_db
    env_ref: DB_PASSWORD     # reference to local .env — NEVER raw secret in Git
  redis:
    enabled: true
    mode: shared
    db_index: 0

archive:
  dump_database: true
  keep_last_dumps: 3

compatibility:
  archived_with_php_patch: "8.4.29"
  archived_with_composer: "2.11.4"
```

---

## 7. سیاست Cleanup ایمن

- حالت پیش‌فرض `dev cleanup` همیشه **`--dry-run`** است.
- دامنه‌های مستقل: `--containers` (فقط پروژه‌های Archived)، `--networks` (فقط `dlab-edge-*` خالی)، `--images` (شامل dangling `<none>` بعد از Rebuild و `:prev` پس از تأیید سلامت)، `--cache`.
- **ممنوعیت مطلق:** `docker compose down -v`، `docker volume prune`، `docker system prune --volumes` و حذف خودکار Volumeها یا فایل‌های آرشیو.

---

## 8. دستورات آینده CLI (`dev`) — فقط طراحی

| دستور | مسئولیت |
| --- | --- |
| `dev create <type> <name>` | ساخت اسکلت پروژه، `dockerlab.yml` و `.env.example` |
| `dev start <name>` | اجرای کانتینر با `dockerlab/php:<ver>`، شبکه `dlab-edge-<name>`، بررسی `php -m` و فعال‌سازی Vhost |
| `dev stop <name>` | توقف کانتینرها (با حفظ کانتینر) بدون حذف Volume |
| `dev restart <name>` | راه‌اندازی مجدد و Reload وب‌سرور |
| `dev archive <name>` | حذف کانتینر/Vhost/شبکه edge خالی (+ Dump اختیاری `*.sql.gz` و `archive-meta.json`) |
| `dev restore <name>` | بازسازی محیط + مقایسه `php -m` با `extensions` + هشدار دقیق در صورت کمبود |
| `dev delete <name>` | حذف صریح و طبقه‌بندی‌شده با تأیید تایپی نام دقیق پروژه/Volume |
| `dev status` / `dev list` | گزارش Read-only پروژه‌ها و منابع |
| `dev cleanup --dry-run` / `--execute` | ممیزی و پاک‌سازی کنترل‌شده |

---

## 9. بازتولیدپذیری بلندمدت و ریسک‌های باقی‌مانده

- تغییر Patch (مثل `8.4.29` → `8.4.35`): اجرای عادی همراه پیام اطلاعاتی.
- نبود نسخه Minor PHP در آینده: توقف با هشدار صریح و پیشنهاد Rebuild از Manifest یا مهاجرت کنترل‌شده.
- نبود یک Extension هنگام `restore`: هشدار دقیق با نام همان Extension (عدم اجرای بی‌سروصدا).
- **ریسک باقی‌مانده:** شبکه مشترک `dockerlab-services` باید فقط به MariaDB/Redis/phpMyAdmin متصل شود و سرویس‌های هر پروژه روی `dlab-edge-<project>` ایزوله بمانند. همچنین فعلاً `infrastructure/nginx` و `infrastructure/apache` از الگوی `dockerlab-proxy` در `docker-compose.yml` استفاده می‌کنند که هنگام اتصال به شبکه `dlab-edge-<project>` به‌صورت غیرتخریبی هماهنگ می‌شوند.

---

## 10. وضعیت تکمیل و گام بعدی واحد پیشنهادی

زیرساخت پایه PHP، وب‌سرورها و سرویس‌های مشترک کامل، تست‌شده و آماده استفاده هستند:
- **انجام‌شده (PHP & Web):** ۳ Image واحد `dockerlab/php:8.3`، `8.4` و `8.5` ساخته شد، تمام تست‌های یکپارچه‌سازی `Nginx` و `Apache` روی هر سه نسخه پاس شدند (`failures=0`) و `18` Image قدیمی (`42` تگ) حذف شدند.
- **انجام‌شده (Shared Services):** `infrastructure/compose.yml` (`dockerlab-infra`) با `mariadb:11.8.10` (`127.0.0.1:3306`)، `redis:7.4.12-alpine` (`127.0.0.1:6379`) و `phpmyadmin:5.2.3-apache` (`127.0.0.1:8091`, پروفایل `tools`) روی شبکه external `dockerlab-services` راه‌اندازی و تست شد.
- **انجام‌شده (WordPress & WooCommerce Template):** قالب ماژولار [templates/wordpress/](../../templates/wordpress/README.md) روی WordPress `7.2` واقعی (`Nginx + 8.5`، `Apache + 8.4`، `Apache + 8.3`) و همچنین سناریوی سنگین‌تر **WooCommerce `11.4.1` + `redis-cache` `3.1.2` + `Imagick` (JPEG/PNG/WebP)** تست شد.
  - مصرف واقعی حافظه زیر بار WooCommerce: `mariadb ~111 MiB`، `redis ~5.8 MiB`، `phpmyadmin ~12.1 MiB`، `nginx/apache ~8.2 MiB`، `php ~109 MiB`.
  - Loopback به `127.0.0.1:<port>` از داخل کانتینر `php` طبق انتظار `cURL error 7` می‌دهد؛ راهکار پیشنهادی برای WP-Cron محلی اجرای مستقیم `php /var/www/html/wp-cron.php` یا استفاده از دامنه محلی روی پورت `80` با alias وب‌سرور است.

### دستورات استاندارد بالاآوردن و خاموش‌کردن امن سرویس‌های مشترک
```bash
# راه‌اندازی فقط MariaDB و Redis
docker compose -f infrastructure/compose.yml --env-file infrastructure/.env up -d

# راه‌اندازی همراه phpMyAdmin
docker compose -f infrastructure/compose.yml --env-file infrastructure/.env --profile tools up -d

# ساخت DB و User مجزا برای یک پروژه جدید
./infrastructure/database/scripts/create-project-db.sh myproject_db myproject_user

# خاموش‌کردن امن (مطلقاً بدون -v تا Volumeها حفظ شوند)
docker compose -f infrastructure/compose.yml --env-file infrastructure/.env --profile tools down
```

- **پیشنهاد برای `WP-CLI` در آینده:** بدون Rebuild کردن Imageهای رسمی `dockerlab/php:*`، از ایمیج رسمی پین‌شده `wordpress:cli-*` به‌عنوان سرویس موقت در پروفایل `cli` یا کانتینر یک‌بارمصرف (`docker compose run --rm wpcli ...`) متصل به شبکه `dlab-edge-<project>` و `dockerlab-services` با `user: "${HOST_UID}:${HOST_GID}"` استفاده شود.
- **بازبینی باقی‌مانده (در انتظار تصمیم کاربر):** فایل‌های قدیمی Profileمحور در `infrastructure/php/` و `httpd:2.4.72-alpine` (`98.4MB`) فعلاً بدون تغییر حفظ شده‌اند.

> **گام بعدی واحد پیشنهادی:** **تست سناریوی سنگین‌تر `WooCommerce` روی همین قالب `templates/wordpress/`** (یا پاک‌سازی/آرشیو فایل‌های قدیمی Profileمحور در `infrastructure/php/`).

**منتظر تأیید شما برای شروع گام بعدی هستم.**

</div>
