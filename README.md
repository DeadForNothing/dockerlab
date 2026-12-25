# DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

A modular local Docker development infrastructure and dependency-free multi-stack CLI (`dev` **`v2.2.0`**) built to run dozens of projects over time **without image explosion, port collisions, or accidental data loss**.

- **Adopt existing local or Git projects (`dev adopt`)** — attach non-Dockerized directories in-place via `SOURCE_DIR` (zero `.git` pollution), `--copy`/`--move`, or safe `git clone --`, with data-driven `detect`/`inspect`, allowlisted `--spec`, mode-`0600` `.env` backup, and optional `--import-db`.

- **Shared canonical images + read-only web configs** — reuse fixed PHP/Python/Node/Go/Rust images and official pinned `nginx:*-alpine` / `httpd:*-alpine` containers with read-only config mounts (`--web-tag`, `dev web switch`, `dev upgrade web/php`).
- **Shared or isolated per-project databases (`--db-version`)** — run on shared MariaDB 11.8 / PostgreSQL 18, or attach an isolated `local-db` container with automatic PostgreSQL `<=17` vs `>=18` volume mount handling.
- **Zero-hardcode adapter architecture** — adding a new stack requires only a folder in `templates/<stack>/` with `adapter.json`.
- **Safe lifecycle, snapshots, and refcount cleanup** — online DB snapshots (`0600` + SHA-256), `dev archive --dump-db`, mid-project `dev service add/remove redis`, and `dev clean` image reference counting protecting `archived` projects.
- **Built-in help, guides, and fast tab completion** — English `dev --help` / `dev help` / `dev guide` plus Bash/Zsh completion powered by `dev __complete` (zero Docker calls during Tab).

## Architecture Overview

```mermaid
flowchart TB
  Host["Host / Browser (127.0.0.1 only)"] --> Edge["Per-Project Edge Network (dlab-edge-&lt;name&gt;)"]
  Edge --> Web["Official Nginx / Apache (RO config mounts, PHP-free)"]
  Edge --> App["Project Runtime (PHP / Python / Node / Go / Rust)"]
  Edge -. "optional local-db" .-> LocalDB["Per-Project DB (no host ports)"]
  App --> Svc["Shared Services Network (dockerlab-services)"]
  Svc --> MariaDB["MariaDB 11.8 LTS (:3306)"]
  Svc --> Redis["Redis 7.4 (:6379)"]
  Svc --> PG["PostgreSQL 18 (:5432, optional)"]
  Svc --> PMA["phpMyAdmin (:8091, optional)"]
```

- **Shared infrastructure** lives in `infrastructure/compose.yml` (`dockerlab-infra`).
- **Per-project runtime** isolates webservers and `local-db` containers strictly inside `dlab-edge-<project>`.
- **Project registry** lives outside Git at `~/.dockerlab/projects.json` (atomic locked writes) to prevent port conflicts across all stacks.

## Supported Stacks

All 6 stacks below are discovered dynamically from `templates/*/adapter.json` and live-tested end-to-end:

| Stack | Pinned Runtime Image | Webserver | Databases (`--db`) | Default Port | Highlights |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`wordpress`** | `dockerlab/php:{8.3,8.4,8.5}` | `nginx` / `apache` | `mariadb` | `8081` | External `wp-config.docker.php`, `--app-version`, `cron` hook, Redis Object Cache ready |
| **`laravel`** | `dockerlab/php:{8.3,8.4,8.5}` | `nginx` / `apache` | `mariadb`, `postgres`, `none` | `8083` (+ Vite `5173`) | Optional `vite`, `queue`, `scheduler` profiles; preserves `APP_KEY` |
| **`python`** | `python:3.13.18-slim-bookworm` | `none` | `mariadb`, `postgres`, `none` | `8000` | Per-project `./src/.venv` (`1000:1000`), optional `worker` profile |
| **`node`** | `node:24.24.0-alpine` | `none` | `mariadb`, `postgres`, `none` | `3000` | `node --watch` hot-reload, optional `worker`, great for APIs & Vite frontends |
| **`go`** | `golang:1.27.5-alpine` | `none` | `mariadb`, `postgres`, `none` | `8080` | Shared mod/build cache volumes (`1000:1000`), optional `worker` profile |
| **`rust`** | `rust:1.100.1-bookworm` | `none` | `mariadb`, `postgres`, `none` | `8084` | Shared Cargo cache (`1000:1000`), per-project `src/target` + `clean-target` hook |

## Shared Infrastructure Services

| Service | Pinned Image | Port (localhost only) | Volume | Default |
| :--- | :--- | :---: | :--- | :---: |
| **MariaDB** | `mariadb:11.8.10` | `127.0.0.1:3306` | `dockerlab_mariadb_data` | Enabled |
| **Redis** | `redis:7.4.12-alpine` | `127.0.0.1:6379` | `dockerlab_redis_data` | Enabled |
| **phpMyAdmin** | `phpmyadmin:5.2.3-apache` | `127.0.0.1:8091` | — | `--profile tools` |
| **PostgreSQL** | `postgres:18.7-alpine` | `127.0.0.1:5432` | `dockerlab_postgres_data` | `--profile postgres` |

## Quickstart

### Prerequisites
- Windows 11 with WSL2 (Ubuntu 24.04) + Docker Desktop, **or** native Linux with Docker Engine & Compose v2
- Python 3.10+ (standard library + `PyYAML`)
- `bash`, `curl`, and `git` (optional `zsh` for Zsh completion)

### 1. Clone and initialize shared infrastructure
```bash
git clone https://github.com/DeadForNothing/dockerlab.git ~/DockerLab
cd ~/DockerLab

# Create local infrastructure/.env (mode 0600, gitignored) with strong random passwords
cp infrastructure/.env.example infrastructure/.env
chmod 600 infrastructure/.env
# Edit infrastructure/.env and replace all REPLACE_WITH_* placeholders

# Create the external shared network once
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.role=shared-services \
  dockerlab-services

# Build canonical shared PHP images (needed for WordPress / Laravel)
./infrastructure/php/scripts/build.sh 8.3 8.4 8.5
```

### 2. Link the `dev` CLI and enable Tab Completion (no `sudo`)
```bash
mkdir -p ~/.local/bin ~/.local/share/bash-completion/completions
ln -sfn ~/DockerLab/cli/dev ~/.local/bin/dev
dev completion bash > ~/.local/share/bash-completion/completions/dev

# Load completion in your current Bash shell (new shells load it automatically on Ubuntu)
source <(dev completion bash)
# For Zsh:
# source <(dev completion zsh)
```

### 3. Common `v2.1.0` Commands
```bash
dev --version                                        # dev 2.1.0
dev infra up                                         # Start MariaDB + Redis
dev stacks                                           # List discovered stack adapters

# Adopt existing local or Git projects (in-place via SOURCE_DIR, zero .git pollution)
dev adopt ./my-laravel-app --dry-run
dev adopt ./my-laravel-app --profile vite --import-db dump.sql.gz --yes
dev adopt https://github.com/org/repo.git --yes

# Create projects (shared DB or isolated local-db via --db-version)
dev create wordpress my-site --web nginx --web-tag 1.30.9-alpine --runtime-version 8.4
dev create wordpress my-wp67 --app-version 6.7.2 --db-version 10.11.20
dev create go my-api --db postgres --db-version 17.12-alpine
dev create node my-web --db none

# Daily lifecycle, snapshots & optional services
dev list
dev status my-site
dev snapshot create my-site --label pre-migration
dev snapshot list my-site
dev service add redis my-api
dev service remove redis my-api

# Official tag lookup, safe web switching, and guarded upgrades with rollback
dev images tags nginx
dev web switch my-site apache
dev upgrade my-site web --tag 1.31.11-alpine
dev upgrade my-site php --version 8.5

# PHP inspection, safe cleanup (protects archived custom images), help & guides
dev php list
dev php check my-site
dev clean --dry-run
dev clean --execute --unused-images
dev guide --list
```

## Security & Data Safety

- **No destructive defaults:** `dev` never runs `docker compose down -v`, `docker volume prune`, `docker system prune -a`, or `docker builder prune`.
- **Policy-gated tags:** `infrastructure/image-policy.json` restricts selectable image tags to pinned official repositories.
- **Protected volumes & archived images:** `dockerlab_mariadb_data`, `dockerlab_redis_data`, `dockerlab_postgres_data`, shared caches, and custom images referenced by `archived` projects are protected (`fail-safe` enabled).
- **Mode `0600` secrets:** `.env` files and SQL dumps/snapshots are gitignored and written atomically with mode `0600`.
- Read [DOCKER_SAFETY.md](./DOCKER_SAFETY.md), [SECURITY.md](./SECURITY.md), and [AGENTS.md](./AGENTS.md) for details.

## Documentation & Community

- **[Full Documentation Index](./documentation/README.md)**
- **[`dev` CLI Reference](./documentation/cli/README.md)**
- **[Shared Database Upgrade & Rollback Guide](./documentation/operations/database-upgrade-guide.md)**
- **[Contributing Guide](./CONTRIBUTING.md)** · **[Security Policy](./SECURITY.md)** · **[Changelog](./CHANGELOG.md)**
- **Stack READMEs:** [WordPress](./templates/wordpress/README.md) · [Laravel](./templates/laravel/README.md) · [Python](./templates/python/README.md) · [Node.js](./templates/node/README.md) · [Go](./templates/go/README.md) · [Rust](./templates/rust/README.md)
- **Archived Legacy Files:** [archive/legacy-php-profiles/](./archive/legacy-php-profiles/README.md)

## License

Released under the [MIT License](./LICENSE) — Copyright (c) 2026 AliReza Jafari.

---

<div dir="rtl" align="right">

# فارسی

زیرساخت توسعه محلی ماژولار بر پایه Docker همراه ابزار خط فرمان چنداستکه و کم‌وابستگی (**`dev` `v2.2.0`**) برای اجرای ده‌ها پروژه در طول زمان **بدون انفجار Image، بدون تداخل پورت و بدون خطر حذف داده‌ها**.

- **Imageهای مشترک + پیکربندی Read-only وب‌سرور** — استفاده مجدد از ایمیج‌های ثابت PHP/Python/Node/Go/Rust و ایمیج‌های رسمی پین‌شده `nginx:*-alpine` و `httpd:*-alpine` با mount فقط-خواندنی (`--web-tag`، `dev web switch`، `dev upgrade web/php`).
- **اتصال پروژه‌های موجود (`dev adopt`):** با `SOURCE_DIR` درجا، `--copy`/`--move` یا کلون Git، همراه تشخیص هوشمند استک، بررسی `composer.json`، `--spec` امن و `--import-db` (`dev guide adopt`).
- **دیتابیس مشترک یا ایزوله به‌ازای هر پروژه (`--db-version`)** — استفاده از MariaDB 11.8 / PostgreSQL 18 مشترک یا ساخت کانتینر `local-db` ایزوله با تشخیص خودکار مسیر Volume در PostgreSQL (`<=17` در برابر `>=18`).
- **معماری آداپتر بدون Hardcode** — افزودن استک جدید فقط با ساخت یک پوشه در `templates/<stack>/` و فایل `adapter.json` انجام می‌شود.
- **چرخه حیات امن، Snapshot آنلاین و `refcount` پاک‌سازی** — اسنپ‌شات آنلاین دیتابیس (`0600` + SHA-256)، `dev archive --dump-db`، افزودن/حذف ایمن `redis` وسط پروژه و حفاظت از ایمیج‌های سفارشی پروژه‌های `archived` در `dev clean`.
- **راهنمای داخلی سه‌لایه و Tab Completion سریع** — `dev --help` / `dev help` / `dev guide` (انگلیسی) همراه تکمیل خودکار Bash/Zsh بدون فراخوانی `docker`.

## استک‌های پشتیبانی‌شده

| استک | Image پین‌شده | وب‌سرور | دیتابیس (`--db`) | پورت پیش‌فرض | ویژگی کلیدی |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`wordpress`** | `dockerlab/php:{8.3,8.4,8.5}` | `nginx` / `apache` | `mariadb` | `8081` | `wp-config.docker.php` خارج از Web Root، `--app-version`، هوک `cron`، آماده Redis |
| **`laravel`** | `dockerlab/php:{8.3,8.4,8.5}` | `nginx` / `apache` | `mariadb`, `postgres`, `none` | `8083` (+ Vite `5173`) | پروفایل‌های اختیاری `vite`/`queue`/`scheduler`؛ حفظ `APP_KEY` |
| **`python`** | `python:3.13.18-slim-bookworm` | `none` | `mariadb`, `postgres`, `none` | `8000` | `./src/.venv` (`1000:1000`) و پروفایل `worker` |
| **`node`** | `node:24.24.0-alpine` | `none` | `mariadb`, `postgres`, `none` | `3000` | `node --watch`، پروفایل `worker` و مناسب Frontend با `--db none` |
| **`go`** | `golang:1.27.5-alpine` | `none` | `mariadb`, `postgres`, `none` | `8080` | Volumeهای کش مشترک (`1000:1000`) و پروفایل `worker` |
| **`rust`** | `rust:1.100.1-bookworm` | `none` | `mariadb`, `postgres`, `none` | `8084` | کش مشترک `cargo` (`1000:1000`)، `src/target` مجزا و هوک `clean-target` |

## پیش‌نیازها و نصب سریع

- Windows 11 با WSL2 (Ubuntu 24.04) و Docker Desktop **یا** لینوکس بومی با Docker Engine و Compose v2
- Python 3.10+ (کتابخانه استاندارد + `PyYAML`)
- `bash`، `curl` و `git` (در صورت نیاز `zsh` برای تکمیل خودکار Zsh)

1. مخزن را کلون کنید، `infrastructure/.env.example` را به `infrastructure/.env` (مجوز `0600`) کپی کرده و رمزهای قوی جایگزین نمایید.
2. شبکه مشترک `dockerlab-services` را یک‌بار بسازید و در صورت نیاز به استک‌های PHP اسکریپت `./infrastructure/php/scripts/build.sh 8.3 8.4 8.5` را اجرا کنید.
3. لینک `ln -sfn ~/DockerLab/cli/dev ~/.local/bin/dev` و تکمیل خودکار `dev completion bash > ~/.local/share/bash-completion/completions/dev` را ایجاد کنید (بدون `sudo`).
4. با `dev infra up` سرویس‌های مشترک را بالا بیاورید و با `dev create <stack> <name>` اولین پروژه خود را بسازید.

## نکات ایمنی و پیوندهای مهم

- ابزار `dev` هرگز `docker compose down -v`، `docker volume prune`، `docker system prune -a` یا `docker builder prune` اجرا نمی‌کند.
- تگ‌های قابل انتخاب فقط از لیست سفید `infrastructure/image-policy.json` پذیرفته می‌شوند.
- فایل‌های `.env` و Dump/Snapshotها با مجوز `0600` ذخیره شده و در `.gitignore` نادیده گرفته می‌شوند.
- پیش از هر تغییر در سرویس‌های مشترک، [راهنمای آپگرید و Rollback دیتابیس](./documentation/operations/database-upgrade-guide.md) و [DOCKER_SAFETY.md](./DOCKER_SAFETY.md) را مطالعه کنید.
- برای مشارکت و گزارش آسیب‌پذیری: [CONTRIBUTING.md](./CONTRIBUTING.md) · [SECURITY.md](./SECURITY.md) · [CHANGELOG.md](./CHANGELOG.md).
- نسخه کامل راهنمای انگلیسی و فارسی به‌صورت هماهنگ در همین فایل و نیز در [README.fa.md](./README.fa.md) در دسترس است.

## مجوز (License)

تحت [مجوز MIT](./LICENSE) منتشر شده است — Copyright (c) 2026 AliReza Jafari.

</div>
