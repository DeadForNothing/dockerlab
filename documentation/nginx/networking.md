# Nginx Networking & Project Isolation

[English](#english) | [فارسی](#فارسی)

---

# English

DockerLab separates two network layers:

1. **Private per-project network** (for example `project-a-internal`): internal communication between PHP-FPM, MariaDB, and Redis for that project.
2. **Shared proxy network (`dockerlab-proxy`)**: only services reachable through Nginx (such as each project's PHP-FPM container) join it.

```text
dockerlab-proxy (external, label: com.dockerlab.managed=true)
    ├── dockerlab-nginx
    ├── site-a-fpm  ──►  site-a-internal  ──►  site-a-db
    └── site-b-fpm  ──►  site-b-internal  ──►  site-b-db
```

## Create & Inspect the Shared Network Safely

```bash
# One-time creation with ownership labels
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy

# Inspect connected containers
docker network inspect dockerlab-proxy
```

> Because the network is declared `external: true`, `docker compose down` on Nginx will never remove or recreate it.

## Manually Attach & Detach a Container

```bash
docker network connect dockerlab-proxy my-php-fpm
docker network disconnect dockerlab-proxy my-php-fpm
```

In real testing (Test 9), `php83` (on network A) and `php85` (on network B) could not reach each other's port `9000` directly, while Nginx reached both.

## Network Audit Note (`dockerlab-proxy` vs. Strict Isolation)

- If both `site-a-fpm` and `site-b-fpm` join the shared `dockerlab-proxy` network, they can technically reach each other on port `9000` (although each project's database and Redis stay isolated on private `*-internal` networks).
- **Stricter approach (recommended with the `dev` CLI):** create a dedicated `dlab-edge-<project>` network per project containing only Nginx/Apache and that project's PHP-FPM container. This pattern works identically for both Nginx and Apache.

---

<div dir="rtl" align="right">

# فارسی

DockerLab دو سطح شبکه را از هم جدا می‌کند:

1. **شبکه خصوصی هر پروژه** (مثلاً `project-a-internal`): برای ارتباط داخلی PHP-FPM با دیتابیس (MariaDB) و Redis همان پروژه.
2. **شبکه مشترک Proxy (`dockerlab-proxy`)**: فقط سرویس‌هایی که باید از طریق Nginx در دسترس باشند (مثل کانتینر PHP-FPM هر پروژه) به آن وصل می‌شوند.

```text
dockerlab-proxy (external, label: com.dockerlab.managed=true)
    ├── dockerlab-nginx
    ├── site-a-fpm  ──►  site-a-internal  ──►  site-a-db
    └── site-b-fpm  ──►  site-b-internal  ──►  site-b-db
```

## ایجاد و مدیریت ایمن شبکه مشترک

```bash
# ایجاد یک‌باره با Label مالکیت
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.component=proxy \
  dockerlab-proxy

# مشاهده تمام کانتینرهای متصل به شبکه
docker network inspect dockerlab-proxy
```

> چون شبکه به‌صورت `external: true` تعریف شده، `docker compose down` روی Nginx آن را حذف یا بازسازی نمی‌کند.

## اتصال و جداسازی دستی یک کانتینر

```bash
docker network connect dockerlab-proxy my-php-fpm
docker network disconnect dockerlab-proxy my-php-fpm
```

در تست واقعی (Test 9)، دو کانتینر `php83` (روی شبکه A) و `php85` (روی شبکه B) نتوانستند مستقیماً به پورت `9000` یکدیگر متصل شوند، در حالی که Nginx به هر دو دسترسی داشت.

## یافته مهم ممیزی شبکه (تفاوت `dockerlab-proxy` مشترک با ایزوله‌سازی کامل)

- اگر دو کانتینر `site-a-fpm` و `site-b-fpm` هر دو هم‌زمان به شبکه مشترک `dockerlab-proxy` متصل شوند، از نظر فنی می‌توانند روی پورت `9000` یکدیگر را ببینند (هرچند دیتابیس و Redis هر پروژه روی شبکه خصوصی `*-internal` کاملاً ایزوله می‌ماند).
- **راه‌حل سخت‌گیرانه‌تر (پیشنهادی برای CLI `dev`):** برای هر پروژه یک شبکه `dlab-edge-<project>` اختصاصی بسازید که فقط Nginx/Apache و PHP-FPM همان پروژه به آن متصل شوند. این الگو با زیرساخت Apache نیز کاملاً سازگار است.

</div>
