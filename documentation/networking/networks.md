# Docker Networks

[English](#english) | [فارسی](#فارسی)

---

# English

Commands for listing and inspecting Docker networks and understanding default network modes.

```bash
# List networks
docker network ls

# Inspect details and connected containers
docker network inspect bridge
```

Default network types in the current environment:
- `bridge`: Default network for standalone containers.
- `host`: Direct sharing of the host network stack.
- `none`: No network access.

In Docker Compose, each project gets an isolated bridge network so services can discover each other by service name (for example `db:3306` or `wordpress-fpm:9000`).

> Removing a shared network can disconnect multiple services; always run `docker network inspect <name>` before `docker network rm`.

---

<div dir="rtl" align="right">

# فارسی

دستورات فهرست‌کردن و بررسی شبکه‌های Docker:

```bash
# لیست شبکه‌ها
docker network ls

# بررسی جزییات و Containerهای متصل
docker network inspect bridge
```

انواع شبکه پیش‌فرض در محیط فعلی:
- `bridge`: شبکه پیش‌فرض کانتینرهای مستقل.
- `host`: اشتراک‌گذاری مستقیم شبکه هاست.
- `none`: بدون دسترسی شبکه.

در Docker Compose برای هر پروژه یک شبکه مجزای Bridge ساخته می‌شود تا سرویس‌ها با نام خود (مثلاً `db:3306` یا `wordpress-fpm:9000`) همدیگر را پیدا کنند.

> حذف Network مشترک می‌تواند ارتباط چند سرویس را قطع کند؛ پیش از `docker network rm` همیشه `docker network inspect <name>` بگیرید.

</div>
