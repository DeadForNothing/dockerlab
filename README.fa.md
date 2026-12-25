<div dir="rtl">

# DockerLab

[English](./README.md) | **فارسی**

زیرساخت توسعه محلی ماژولار بر پایه Docker همراه یک ابزار خط فرمان چنداستکه و کم‌وابستگی (**`dev`**) برای اجرای ده‌ها پروژه در طول زمان **بدون انفجار Image، بدون تداخل پورت و بدون خطر حذف داده‌ها**.

- **یک Image مشترک به ازای هر استک/نسخه** — پروژه‌ها از Imageهای رسمی و ثابت استفاده می‌کنند و تنظیمات هر پروژه در زمان اجرا از طریق `dockerlab.yml` و فایل `.env` (`0600`) اعمال می‌شود.
- **معماری آداپتر بدون Hardcode** — افزودن زبان یا فریم‌ورک جدید فقط با ساخت یک پوشه در `templates/<stack>/` و فایل `adapter.json` انجام می‌شود.
- **بایگانی و بازیابی امن پروژه‌ها** — دستور `dev archive --dump-db` کانتینرهای موقت و شبکه `dl-edge-*` را پاک می‌کند اما سورس، تنظیمات و Volumeهای دیتابیس کاملاً حفظ می‌شوند.
- **راهنمای داخلی سه‌لایه و Tab Completion سریع** — `dev --help` / `dev help` / `dev guide` (انگلیسی) همراه تکمیل خودکار Bash/Zsh بدون فراخوانی `docker`.

---

## معماری کلان

</div>

```mermaid
flowchart TB
  Host["Host / Browser (127.0.0.1 only)"] --> Edge["Per-Project Edge Network (dl-edge-&lt;name&gt;)"]
  Edge --> Web["Nginx / Apache (optional, PHP-free)"]
  Edge --> App["Project Runtime (PHP / Python / Node / Go / Rust)"]
  App --> Svc["Shared Services Network (dockerlab-services)"]
  Svc --> MariaDB["MariaDB 11.8 LTS (:3306)"]
  Svc --> Redis["Redis 7.4 (:6379)"]
  Svc --> PG["PostgreSQL 18 (:5432, optional)"]
  Svc --> PMA["phpMyAdmin (:8091, optional)"]
```

<div dir="rtl">

- **سرویس‌های مشترک** در `infrastructure/compose.yml` (`dockerlab-infra`) قرار دارند.
- **وب‌سرورها** (Nginx / Apache بدون PHP) فقط به شبکه اختصاصی `dl-edge-<project>` متصل می‌شوند و سرویس برنامه برای دسترسی به DB/Redis به `dockerlab-services` متصل است.
- **رجیستری پروژه‌ها** بیرون از Git در `~/.dockerlab/projects.json` (نوشتن اتمی با قفل) نگهداری می‌شود تا تداخل پورت در تمام استک‌ها جلوگیری شود.

---

## استک‌های پشتیبانی‌شده

تمام ۶ استک زیر به‌صورت پویا از `templates/*/adapter.json` کشف می‌شوند و همگی **تست زنده End-to-End** شده‌اند:

| استک | Image پین‌شده | وب‌سرور | دیتابیس (`--db`) | پورت پیش‌فرض | ویژگی کلیدی |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`wordpress`** | `dockerlab/php:{8.3,8.4,8.5}` | `nginx` / `apache` | `mariadb` | `8081` | `wp-config.docker.php` خارج از Web Root، هوک `cron`، آماده برای Redis Object Cache |
| **`laravel`** | `dockerlab/php:{8.3,8.4,8.5}` | `nginx` / `apache` | `mariadb`, `postgres`, `none` | `8083` (+ Vite `5173`) | پروفایل‌های اختیاری `vite`/`queue`/`scheduler`؛ حفظ `APP_KEY` |
| **`python`** | `python:3.13.18-slim-bookworm` | `none` | `mariadb`, `postgres`, `none` | `8000` | محیط مجازی `./src/.venv` (`1000:1000`) و پروفایل `worker` |
| **`node`** | `node:24.24.0-alpine` | `none` | `mariadb`, `postgres`, `none` | `3000` | هات‌ریلود `node --watch`، پروفایل `worker` و مناسب Frontend با `--db none` |
| **`go`** | `golang:1.27.5-alpine` | `none` | `mariadb`, `postgres`, `none` | `8080` | Volumeهای کش مشترک (`1000:1000`) و پروفایل `worker` |
| **`rust`** | `rust:1.100.1-bookworm` | `none` | `mariadb`, `postgres`, `none` | `8084` | کش مشترک `cargo` (`1000:1000`)، `src/target` مجزا و هوک `clean-target` |

---

## سرویس‌های مشترک زیرساخت

| سرویس | Image پین‌شده | پورت (فقط `localhost`) | Volume | وضعیت پیش‌فرض |
| :--- | :--- | :---: | :--- | :---: |
| **MariaDB** | `mariadb:11.8.10` | `127.0.0.1:3306` | `dockerlab_mariadb_data` | فعال |
| **Redis** | `redis:7.4.12-alpine` | `127.0.0.1:6379` | `dockerlab_redis_data` | فعال |
| **phpMyAdmin** | `phpmyadmin:5.2.3-apache` | `127.0.0.1:8091` | — | `--profile tools` |
| **PostgreSQL** | `postgres:18.7-alpine` | `127.0.0.1:5432` | `dockerlab_postgres_data` | `--profile postgres` |

---

## شروع سریع

### پیش‌نیازها
- Docker Engine با Compose v2 (Docker Desktop یا لینوکس؛ پشتیبانی کامل از WSL2 Ubuntu)
- Python 3.10+ (کتابخانه استاندارد + `PyYAML`)
- Bash 4/5 (و در صورت تمایل Zsh برای تکمیل خودکار Zsh)

### ۱. دریافت پروژه و آماده‌سازی سرویس‌های مشترک

</div>

```bash
git clone <YOUR_REPO_URL> ~/DockerLab
cd ~/DockerLab

# ساخت فایل محلی infrastructure/.env (مجوز 0600، خارج از Git) با رمزهای قوی تصادفی
cp infrastructure/.env.example infrastructure/.env
chmod 600 infrastructure/.env
# مقادیر REPLACE_WITH_* را با رمزهای واقعی تصادفی جایگزین کنید

# ساخت شبکه مشترک فقط یک‌بار
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.role=shared-services \
  dockerlab-services

# ساخت Imageهای رسمی PHP و وب‌سرورها (فقط برای استک‌های PHP لازم است)
./infrastructure/php/scripts/build.sh 8.3 8.4 8.5
docker compose -f infrastructure/nginx/docker-compose.yml build
docker compose -f infrastructure/apache/docker-compose.yml build
```

<div dir="rtl">

### ۲. لینک کردن `dev` CLI و فعال‌سازی Tab Completion (بدون `sudo`)

</div>

```bash
mkdir -p ~/.local/bin ~/.local/share/bash-completion/completions
ln -sfn ~/DockerLab/cli/dev ~/.local/bin/dev
dev completion bash > ~/.local/share/bash-completion/completions/dev

# فعال‌سازی در نشست فعلی Bash (در Ubuntu شل‌های جدید به‌صورت خودکار بارگذاری می‌کنند)
source <(dev completion bash)
# برای Zsh:
# source <(dev completion zsh)
```

<div dir="rtl">

### ۳. ساخت و مدیریت اولین پروژه

</div>

```bash
dev infra up                                         # راه‌اندازی MariaDB + Redis
dev stacks                                           # مشاهده تمام آداپترهای کشف‌شده
dev create wordpress my-site --web nginx --runtime-version 8.4
dev create go my-api --db postgres
dev create node my-web --db none

dev list                                             # فهرست تمام پروژه‌ها
dev logs my-api app --tail 50
dev archive my-api --dump-db                         # آزادسازی رم؛ حفظ سورس و Volumeها
dev restore my-api                                   # بازسازی محیط از Imageهای مشترک
```

<div dir="rtl">

### ۴. راهنمای داخلی و Topic Guideها

</div>

```bash
dev --help
dev --version
dev help infra up
dev guide --list
dev guide quickstart
dev guide stacks
dev guide rust
```

<div dir="rtl">

---

## افزودن استک یا زبان جدید (بدون تغییر کد هسته)

کافی است یک پوشه در `templates/<stack>/` بسازید:
1. **`adapter.json`** — مشخصات runtime، `allowed_webservers`، `default_database`/`allowed_databases`، `ports`، `shared_cache_volumes` اختیاری، `secrets`، `modes`، `healthcheck` و `hooks`.
2. **`compose.yml`، `dockerlab.yml`، `.env.example` و `.gitignore`**.
3. **`adapter.sh`** *(اختیاری، `chmod +x`)* — هوک‌های اختصاصی استک (`post_create`، `sync_env`، `post_start` و هوک‌های `dev run`).
4. **`guide.md`** *(اختیاری)* — راهنمای انگلیسی کوتاه برای `dev guide <stack>` (در صورت نبود، به‌صورت خودکار از `adapter.json` تولید می‌شود).

استک جدید بلافاصله در `dev stacks`، `dev create`، `dev guide` و Tab Completion ظاهر می‌شود.

---

## قوانین ایمنی

- **ممنوعیت دستورات مخرب:** ابزار `dev` هرگز `docker compose down -v`، `docker volume prune`، `docker system prune -a` یا `docker builder prune` اجرا نمی‌کند.
- **حفاظت از Volumeها:** `dockerlab_mariadb_data`، `dockerlab_redis_data`، `dockerlab_postgres_data` و کش‌های مشترک در `stop`/`archive`/`delete`/`cleanup` حفظ می‌شوند.
- **پاک‌سازی امن:** `dev clean` پیش‌فرض `--dry-run` است و فقط کانتینرهای موقت متوقف‌شده، شبکه‌های خالی `dl-edge-*` و dangling imageها را نمایش/پاک می‌کند.
- **تأیید صریح حذف:** دستور `dev delete` همیشه نیازمند `--confirm <name>` است.
- **ایمنی Secretها:** فایل‌های `.env` خارج از Git هستند و با مجوز `0600` به‌صورت اتمی نوشته می‌شوند.

برای مطالعه جزئیات، [DOCKER_SAFETY.md](./DOCKER_SAFETY.md) و [AGENTS.md](./AGENTS.md) را ببینید.

---

## فهرست مستندات

- **[مستندات کامل DockerLab](./documentation/README.md)**
- **[راهنمای کامل `dev` CLI](./documentation/cli/README.md)**
- **[معماری نهایی Runtime و چرخه حیات پروژه](./documentation/architecture/runtime-and-cli-readiness.md)**
- **[قوانین ایمنی](./DOCKER_SAFETY.md)**
- **راهنمای قالب‌ها:** [WordPress](./templates/wordpress/README.md) · [Laravel](./templates/laravel/README.md) · [Python](./templates/python/README.md) · [Node.js](./templates/node/README.md) · [Go](./templates/go/README.md) · [Rust](./templates/rust/README.md)
- **آرشیو فایل‌های قدیمی:** [archive/legacy-php-profiles/](./archive/legacy-php-profiles/README.md)

---

## مجوز (License)

تحت [مجوز MIT](./LICENSE) منتشر شده است — Copyright (c) 2026 AliReza Jafari.

</div>
