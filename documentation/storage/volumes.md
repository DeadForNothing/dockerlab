# مدیریت Volumeها

Volumeها محل نگهداری داده‌های پایدار (مثل دیتابیس MariaDB) هستند و **مستقل از عمر Container** زنده می‌مانند.

## تفاوت با Bind Mount

| ویژگی | Volume | Bind Mount |
| --- | --- | --- |
| مدیریت | توسط Docker | مسیر مستقیم روی هاست/WSL |
| کاربرد اصلی | داده‌های دیتابیس (`wp-lab_db_data`) | سورس‌کد و فایل‌های `php.ini` |
| سرعت در WSL2 | عالی | عالی وقتی مسیر داخل `/home/...` باشد |

## دستورات امن بررسی Volume

```bash
# لیست تمام Volumeها
docker volume ls

# بررسی Label، پروژه مالک و Mountpoint (مثال واقعی در همین سیستم)
docker volume inspect wp-lab_db_data

# بررسی تمام Containerهای متصل (فعال و متوقف)
docker ps -a --filter volume=wp-lab_db_data
```

## وضعیت واقعی در محیط فعلی

- در حال حاضر هیچ Volumeای روی Docker وجود ندارد؛ Volume آزمایشی قدیمی `wp-lab_db_data` و پوشه `templates/wordpress/` با تأیید صریح کاربر پاک‌سازی شدند.
- قوانین ایمنی [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) همچنان برای تمام Volumeهای آینده لازم‌الاجرا هستند.

## چه دستوری داده را حفظ می‌کند و چه دستوری حذف می‌کند؟

- **حفظ می‌کند:** `docker compose stop`، `docker compose restart`، `docker compose down` (بدون `-v`)، `docker rm <container>` (بدون `-v`).
- **حذف می‌کند (ممنوع بدون تأیید صریح):** `docker compose down -v`، `docker volume rm`، `docker volume prune`، `docker system prune --volumes`، `docker rm -v`.
