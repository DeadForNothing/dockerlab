# Volume Management

[English](#english) | [فارسی](#فارسی)

---

# English

Volumes store persistent data (such as MariaDB databases) and survive **independently of container lifecycles**.

## Volume vs. Bind Mount

| Feature | Volume | Bind Mount |
| --- | --- | --- |
| Managed by | Docker | Direct path on host/WSL |
| Primary use | Database data (`wp-lab_db_data`) | Source code and `php.ini` files |
| WSL2 performance | Excellent | Excellent when kept inside `/home/...` |

## Safe Volume Inspection Commands

```bash
# List all volumes
docker volume ls

# Inspect labels, owning project, and mountpoint (real example on this system)
docker volume inspect wp-lab_db_data

# Check all attached containers (running and stopped)
docker ps -a --filter volume=wp-lab_db_data
```

## Current Environment Status

- No Docker volumes currently exist; the legacy test volume `wp-lab_db_data` and `templates/wordpress/` folder were cleaned up with explicit user confirmation.
- All rules in [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) continue to apply to every future volume.

## Which Commands Preserve vs. Delete Data?

- **Preserves data:** `docker compose stop`, `docker compose restart`, `docker compose down` (without `-v`), `docker rm <container>` (without `-v`).
- **Deletes data (forbidden without explicit confirmation):** `docker compose down -v`, `docker volume rm`, `docker volume prune`, `docker system prune --volumes`, `docker rm -v`.

---

<div dir="rtl" align="right">

# فارسی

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

</div>
