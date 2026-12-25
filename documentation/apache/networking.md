# معماری شبکه Apache و جداسازی پروژه‌ها

Apache از همان الگوی شبکه‌بندی Nginx پیروی می‌کند:
- شبکه `dockerlab-proxy` به‌صورت `external: true` (با Label مالکیت `com.dockerlab.managed=true`) تعریف شده تا `docker compose down` آن را حذف نکند.
- هیچ IP ثابتی در تنظیمات وجود ندارد؛ تمام Upstreamها با نام سرویس روی DNS داخلی Docker (`127.0.0.11`) Resolve می‌شوند.

## نکته معماری مشترک با Nginx

اگر چندین PHP-FPM به‌طور هم‌زمان به شبکه مشترک `dockerlab-proxy` متصل شوند، از نظر فنی می‌توانند پورت `9000` یکدیگر را ببینند (گرچه دیتابیس و Redis هر پروژه روی شبکه خصوصی `*-internal` ایزوله می‌ماند). برای ایزوله‌سازی کامل بین پروژه‌ها در فاز CLI آینده، استفاده از شبکه اختصاصی `dl-edge-<project>` بین Web Server (Apache یا Nginx) و PHP-FPM همان پروژه توصیه می‌شود.
