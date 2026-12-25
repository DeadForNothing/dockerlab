# شبکه‌های Docker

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
