# راهنمای `dev` CLI چنداستکه در DockerLab (MVP v1)

ابزار `dev` (`~/DockerLab/cli/dev`، لینک‌شده در `~/.local/bin/dev`) یک CLI ماژولار و **مستقل از استک** برای مدیریت چرخه حیات پروژه‌ها در DockerLab است. هسته CLI هیچ نام استکی را Hardcode نمی‌کند و همه استک‌ها از طریق **Adapter Manifest** (`templates/<stack>/adapter.json`) کشف می‌شوند.

> در نسخه فعلی، تمام ۶ استک **`wordpress`**، **`laravel`** (همراه پروفایل‌های اختیاری **`vite`**، **`queue`** و **`scheduler`**)، **`python`** (FastAPI/Django/Worker با `webserver: none` و `./src/.venv`)، **`node`** (Express/Fastify/Nest/Next/Nuxt/Vite با `node:24.24.0-alpine` و پروفایل اختیاری **`worker`**)، **`go`** (`golang:1.27.5-alpine` با کش مشترک و پروفایل اختیاری **`worker`**) و **`rust`** (`rust:1.100.1-bookworm` با کش مشترک `cargo`، `clean-target` و پروفایل اختیاری **`worker`**) به‌صورت واقعی **End-to-End تست و تأیید شده‌اند**. افزودن استک‌های آینده (`custom`) نیازی به تغییر کد هسته ندارد.

---

## ۱. دستورات اصلی

```bash
# راهنمای تعاملی (انگلیسی)، نسخه و Topic Guideها
dev -h / dev --help
dev -V / dev --version
dev --no-color --help
dev help [command] [subcommand]   # مثلاً: dev help infra up | dev help php enable
dev guide --list                  # فهرست موضوعات عمومی و استک‌های کشف‌شده
dev guide [topic] [--pager]       # quickstart, stacks, db, profiles, lifecycle, php, safety یا نام استک
dev guide --all | grep -i postgres
dev completion bash > ~/.local/share/bash-completion/completions/dev
dev completion zsh                # چاپ اسکریپت سازگار با Zsh/compdef

# کشف تگ‌های رسمی (کش محلی ۲۴ ساعته)، سوییچ وب‌سرور و ارتقای امن وب‌سرور/PHP (همراه گارد سازگاری و Rollback)
dev images tags <service> [--refresh] [--limit N] [--json]
dev web switch <name> <nginx|apache> [--tag <tag>]
dev upgrade <name> web --tag <tag>
dev upgrade <name> php --version <8.x> [--force]

# مدیریت سرویس‌های مشترک (هرگز -v اجرا نمی‌کند) — راهنمای آپگرید: ../operations/database-upgrade-guide.md
dev infra up [--tools] [--postgres]
dev infra status
dev infra down

# فهرست Adapterهای موجود
dev stacks

# ساخت پروژه جدید (تخصیص خودکار پورت آزاد، انتخاب DB مشترک یا local-db، تولید .env امن 0600 و کش مشترک)
dev create <stack> <name> [--port <p>] [--extra-port name=port] [--dir <path>] \
           [--runtime-version <v>] [--app-version <ver>] [--web <type>] [--web-tag <tag>] \
           [--db mariadb|postgres|none] [--db-version <tag>] [--mode fresh|empty] \
           [--tools] [--no-start] [--dry-run]

# ثبت غیرتخریبی پروژه‌ای که قبلاً دستی ساخته شده (بدون دست‌زدن به فایل‌ها)
dev register <path>

# چرخه روزمره
dev list [--state running|stopped|archived|configured] [--stack <st>]
dev status [name]
dev start <name> [--tools]
dev stop <name>          # حفظ کانتینرها و Volumeها برای start سریع
dev restart <name>       # sync + recreate
dev sync <name>          # بازسازی .env از dockerlab.yml با حفظ رمزها و Saltهای موجود

# Snapshot آنلاین دیتابیس (بدون توقف کانتینرها — MariaDB و PostgreSQL)
dev snapshot create <name> [--label <slug>]
dev snapshot list <name>
dev snapshot restore <name> <id-or-path> --confirm <name>
dev snapshot delete <name> <id-or-path> --confirm <name>

# مدیریت سرویس‌های اختیاری وسط پروژه (بدون بازنویسی APP_KEY/DB_PASSWORD/درایورها)
dev service list <name>
dev service add redis <name>
dev service remove redis <name> [--force]

# بایگانی و بازیابی پروژه‌ها (بدون انفجار Image)
dev archive <name> [--dump-db]              # خروجی *.sql.gz با مجوز 0600 + archive-meta.json
dev restore <name> [--restore-db <file>] [--no-start]

# حذف صریح (نیازمند تأیید دقیق نام پروژه)
dev delete <name> --runtime-only --confirm <name>
dev delete <name> --purge-all --confirm <name>

# ابزارهای روزمره، PHP Runtime و پاک‌سازی امن
dev logs <name> [service] [--tail 50]
dev exec <name> <service> -- <cmd...>
dev run <name> <hook>    # مثلاً در WordPress: dev run my-site cron
dev php list             # جدول Imageهای مشترک dockerlab/php:* + هش + پروژه‌های متصل
dev php check <name>     # تطابق Extensionهای dockerlab.yml با Image واقعی
dev php enable <ext> <name>
dev php disable <ext> <name>
dev clean --dry-run      # alias کوتاه برای dev cleanup (پیش‌فرض همیشه dry-run + شمارش ارجاع ایمیج)
dev cleanup --execute [--containers] [--networks] [--dangling-images] [--unused-images]
```

---

## ۲. کار با پروژه‌های بایگانی‌شده

وقتی روی یک پروژه کار نمی‌کنید:
1. `dev archive <name> --dump-db` کانتینرهای موقت و شبکه `dl-edge-<name>` خالی را حذف می‌کند، یک Dump فشرده (`0600`) در `.dockerlab/archives/` و فایل `.dockerlab/archive-meta.json` می‌سازد؛ **سورس، `dockerlab.yml` و Volumeهای دیتابیس کاملاً حفظ می‌شوند**.
2. ماه‌ها بعد با `dev restore <name>` محیط دقیقاً از روی Imageهای مشترک بازسازی می‌شود و تطابق Extensionهای `dockerlab.yml` با خروجی واقعی Runtime (مثل `php -m`) چک و در صورت کمبود هشدار داده می‌شود.
3. Import دیتابیس از Dump **هرگز خودکار نیست** و فقط با فلگ صریح `--restore-db <file>` انجام می‌شود.

---

## ۳. راهنمای افزودن Adapter جدید (`laravel`، `inertia-react`، `python`، `custom`)

برای اضافه کردن هر استک جدید **هیچ تغییری در `~/DockerLab/cli/` لازم نیست**؛ کافی است یک پوشه در `~/DockerLab/templates/<stack>/` بسازید:

1. **`adapter.json`** — مشخصات استک:
   - `stack`: نام یکتا (مثلاً `"laravel"`, `"inertia-react"`, `"python"`)
   - `projects_dir`: مسیر پیش‌فرض (مثلاً `"~/Projects/laravel"`)
   - `default_runtime`: شامل `name` (`php`/`python`/`node`)، `version`، `supported_versions`، `service` و `extensions_check_cmd`
   - `allowed_webservers` / `default_webserver`: آرایه‌ای از `nginx`، `apache` یا `none`
   - `ports`: لیست پورت‌های اصلی و فرعی (مثلاً `app` و `vite` / `api`)
   - `services`: فعال بودن پیش‌فرض `mariadb` و `redis`
   - `default_database` / `allowed_databases`: انتخاب موتور دیتابیس مجاز (`mariadb`، `postgres`، `none`) — مثلاً WordPress فقط `["mariadb"]`
   - `shared_cache_volumes`: Volumeهای کش مشترک غیردیتابیسی (مثلاً `dockerlab_go_mod_cache`، `dockerlab_cargo_cache`) که CLI پیش از اجرا مالکیت `1000:1000` آن‌ها را تنظیم می‌کند
   - `secrets`: کلیدهای محرمانه‌ای که باید به‌صورت امن (`#`, `$`, نقل‌قول و فاصله ممنوع) تولید و در `sync` حفظ شوند
   - `hooks`: نام Hookها و دستور اجرای اسکریپت (مثلاً `post_create`, `post_start`, `cron`, `artisan`, `vite`, `pytest`)
2. **`compose.yml`، `dockerlab.yml`، `.env.example`** — قالب واقعی پروژه.
3. **`adapter.sh` (اختیاری، `chmod +x`)** — منطق اختصاصی همان استک که با متغیرهای `DL_STACK`، `DL_PROJECT_PATH`، `DL_PROJECT_NAME`، `DL_CREATE_MODE`، `DL_HOST_UID` و `DL_HOST_GID` صدا زده می‌شود.
4. **`guide.md` (اختیاری، انگلیسی کوتاه)** — اگر داخل `templates/<stack>/` وجود داشته باشد، دستور `dev guide <stack>` دقیقاً همان را نمایش می‌دهد (و در `dev create` داخل پروژه کپی نمی‌شود). اگر نباشد، یک راهنمای استاندارد به‌صورت خودکار از فیلدهای `adapter.json` تولید می‌شود.

> **رجیستری مرکزی:** تمام پروژه‌ها در `~/.dockerlab/projects.json` (بیرون از Git، نوشتن اتمی با قفل) ثبت می‌شوند تا تداخل پورت در **همه استک‌ها** تشخیص داده شود.
> **دورزدن Proxy روی localhost:** تمام Healthcheckهای داخلی روی `127.0.0.1` بدون عبور از `HTTP_PROXY`/`HTTPS_PROXY` اجرا می‌شوند.

---

## ۴. فعال‌سازی Tab Completion (Bash و Zsh)

تکمیل خودکار با هندلر سریع و مخفی `dev __complete` کار می‌کند که **هرگز دستور `docker` را صدا نمی‌زند** و فقط فایل‌های محلی (`adapter.json`ها، `projects.json` و `extensions.json`) را می‌خواند.

### Bash (بدون نیاز به `sudo` و بدون دست‌زدن به `~/.bashrc`)
در Ubuntu 24.04 مسیر کاربر به‌صورت خودکار در شل‌های جدید بارگذاری می‌شود:

```bash
mkdir -p ~/.local/share/bash-completion/completions
dev completion bash > ~/.local/share/bash-completion/completions/dev
```

برای فعال‌سازی در **همین نشست فعلی**:

```bash
source <(dev completion bash)
```

### Zsh (در صورت نصب بودن `zsh`)
```zsh
source <(dev completion zsh)
```

(برای بارگذاری دائمی در Zsh، خط بالا را پس از `compinit` در `~/.zshrc` اضافه کنید.)
