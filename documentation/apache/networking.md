# Apache Networking & Project Isolation

[English](#english) | [فارسی](#فارسی)

---

# English

Apache follows the same networking pattern as Nginx:

- `dockerlab-proxy` is declared as `external: true` (with ownership label `com.dockerlab.managed=true`) so `docker compose down` does not remove it.
- No hardcoded IPs exist in configs; all upstreams resolve by service name through Docker's internal DNS (`127.0.0.11`).

## Shared Note with Nginx

If multiple PHP-FPM containers join the shared `dockerlab-proxy` network simultaneously, they can technically reach each other on port `9000` (while each project's database and Redis stay isolated on private `*-internal` networks). For strict per-project isolation, use a dedicated `dlab-edge-<project>` network containing only that project's web server (Apache or Nginx) and PHP-FPM container.

---

<div dir="rtl" align="right">

# فارسی

Apache از همان الگوی شبکه‌بندی Nginx پیروی می‌کند:

- شبکه `dockerlab-proxy` به‌صورت `external: true` (با Label مالکیت `com.dockerlab.managed=true`) تعریف شده تا `docker compose down` آن را حذف نکند.
- هیچ IP ثابتی در تنظیمات وجود ندارد؛ تمام Upstreamها با نام سرویس روی DNS داخلی Docker (`127.0.0.11`) Resolve می‌شوند.

## نکته معماری مشترک با Nginx

اگر چندین PHP-FPM به‌طور هم‌زمان به شبکه مشترک `dockerlab-proxy` متصل شوند، از نظر فنی می‌توانند پورت `9000` یکدیگر را ببینند (گرچه دیتابیس و Redis هر پروژه روی شبکه خصوصی `*-internal` ایزوله می‌ماند). برای ایزوله‌سازی کامل بین پروژه‌ها، استفاده از شبکه اختصاصی `dlab-edge-<project>` بین Web Server (Apache یا Nginx) و PHP-FPM همان پروژه توصیه می‌شود.

</div>
