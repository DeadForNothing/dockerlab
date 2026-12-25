# Security Policy

[English](#english) | [فارسی](#فارسی)

---

# English

## Security Model in DockerLab (`v2.1.0`)

DockerLab is designed strictly for **local development**, with strong defense-in-depth defaults:

- **Allowlisted official image tags (`infrastructure/image-policy.json`):** `dev` validates tags strictly (rejecting arbitrary repositories, digests, path traversal, shell metacharacters, `latest`, and `stable` aliases).
- **Localhost-only port binding:** Published ports bind exclusively to `127.0.0.1`.
- **Network isolation:** Webservers (`nginx`/`apache`) and per-project `local-db` containers attach ONLY to `dlab-edge-<project>` (never to `dockerlab-services`), and `local-db` publishes zero host ports.
- **File permissions & secret handling:** Root `.env`, `src/.env`, SQL archives, and online snapshots are created atomically with mode `0600` and excluded via `.gitignore`. Admin DB passwords are never copied into application `src/.env` files or printed in CLI output.
- **Safe project adoption (`dev adopt`):** `--spec` and embedded `dockerlab.yml`/`.dockerlab.yml` files are parsed strictly with `yaml.safe_load` against a field allowlist (no scripts, commands, arbitrary images, or volumes). Git clones use `--` to prevent option injection. `<source>/.env` is backed up with mode `0600` before first sync, and secret values are never printed by `inspect`.
- **No destructive defaults:** `dev` never executes `docker compose down -v`, `docker volume prune`, `docker system prune -a`, or `docker builder prune`. `dev clean` protects `archived` projects and enables `fail-safe` refusal when project metadata cannot be read.

## Reporting a Vulnerability

Please **do NOT open a public GitHub issue** for security vulnerabilities.

Instead, report vulnerabilities privately via **GitHub Security Advisories** on the repository (`Security` tab -> `Report a vulnerability`) with:
- Affected command, template, or file path
- Steps to reproduce (without sharing real secrets or credentials)
- Expected vs actual behavior and potential impact

We will acknowledge reports and coordinate a fix before public disclosure.

---

<div dir="rtl" align="right">

# فارسی

## مدل امنیتی DockerLab (`v2.1.0`)

DockerLab به‌صورت تخصصی برای **توسعه محلی** طراحی شده و به‌صورت پیش‌فرض اصول امنیتی زیر را رعایت می‌کند:

- **لیست سفید تگ‌های رسمی (`infrastructure/image-policy.json`):** دستور `dev` فقط تگ‌های مجاز و پین‌شده مخازن رسمی را می‌پذیرد و نام ریپازیتوری دلخواه، کاراکترهای غیرمجاز، `latest` و `stable` را رد می‌کند.
- **اتصال پورت‌ها فقط روی `127.0.0.1`:** هیچ سرویسی روی تمام رابط‌های شبکه (`0.0.0.0`) منتشر نمی‌شود.
- **ایزولاسیون شبکه:** وب‌سرورها (`nginx`/`apache`) و کانتینرهای `local-db` فقط روی شبکه اختصاصی `dlab-edge-<project>` قرار می‌گیرند (بدون دسترسی به `dockerlab-services` و بدون پورت روی میزبان).
- **مجوز `0600` و ایزولاسیون رمزها:** فایل‌های `.env`، بکاپ‌های `archive` و `snapshot`ها به‌صورت اتمی با مجوز `0600` نوشته شده و در `.gitignore` قرار دارند. رمزهای مدیریتی دیتابیس هرگز وارد `src/.env` نمی‌شوند و در ترمینال چاپ نمی‌گردند.
- **اتصال امن پروژه‌های موجود (`dev adopt`):** فایل `--spec` و `.dockerlab.yml`/`dockerlab.yml` داخل سورس فقط با `yaml.safe_load` و فهرست سفید فیلدها خوانده می‌شوند (بدون اجرای اسکریپت از ریپوی غریبه). کلون Git از جداکننده `--` استفاده می‌کند، پیش از اولین هم‌گام‌سازی بکاپ `0600` از `<source>/.env` ساخته می‌شود و `inspect` هرگز Secret چاپ نمی‌کند.
- **ممنوعیت دستورات مخرب:** `dev` هرگز `docker compose down -v`، `docker volume prune`، `docker system prune -a` یا `docker builder prune` اجرا نمی‌کند. پاک‌سازی `dev clean` از ایمیج‌های پروژه‌های `archived` محافظت کرده و در حالت خطای خواندن متادیتا با `fail-safe` متوقف می‌شود.

## گزارش محرمانه آسیب‌پذیری

لطفاً آسیب‌پذیری‌های امنیتی را **در Issue عمومی GitHub ثبت نکنید**.

در عوض از طریق **GitHub Security Advisories** (تب `Security` در مخزن -> `Report a vulnerability`) به‌صورت خصوصی گزارش دهید و موارد زیر را ذکر کنید:
- دستور، قالب یا مسیر فایل آسیب‌پذیر
- مراحل بازتولید (بدون ارسال رمز یا اطلاعات واقعی)
- رفتار مورد انتظار در برابر رفتار واقعی و اثر احتمالی

</div>
