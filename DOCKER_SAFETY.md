# قوانین ایمنی Docker در پروژه DockerLab (`DOCKER_SAFETY.md`)

این سند مرجع اصلی و اجباری تمام عملیات Docker در DockerLab است. هیچ کاربر، اسکریپت یا دستیار هوش مصنوعی (از جمله Antigravity) مجاز نیست خلاف این قوانین عمل کند.

---

## 1. اصل طلایی: حفاظت مطلق از داده‌ها

**هیچ‌وقت فرض نکن یک Volume بلااستفاده است فقط چون در حال حاضر Container فعالی به آن متصل نیست.**

مثال واقعی در همین محیط: Volume با نام `wp-lab_db_data` ممکن است در حالتی که صفر Container فعال است همچنان **162.5MB داده واقعی دیتابیس** داشته باشد.

---

## 2. دستورات ممنوع بدون تأیید صریح و مشخص کاربر

اجرای هیچ‌یک از دستورات زیر بدون تأیید صریح، مشخص و موردی کاربر مجاز **نیست**:

```bash
docker compose down -v
docker volume rm
docker volume prune
docker system prune --volumes
docker system prune -a
docker rm -v
docker container prune
docker system prune
```

همچنین موارد زیر نیازمند تأیید صریح هستند:

- حذف هر نوع Volume (حتی اگر `LINKS = 0` باشد)
- حذف داده‌های دیتابیس (MariaDB/MySQL/Redis)
- حذف Bind Mountهای پروژه یا فایل‌های پروژه
- حذف Imageهایی که ممکن است توسط پروژه دیگری استفاده شوند
- حذف Networkهای مشترک
- حذف Containerهای پروژه‌های خارج از DockerLab
- اجرای اسکریپت‌های Clean یا Reset با اثر تخریبی
- اجرای دستورات SQL حذف یا بازنشانی (`DROP`, `TRUNCATE`, `DELETE` بدون محدودیت)

---

## 3. پروتکل اجباری ۷ مرحله‌ای قبل از هرگونه حذف Volume

1. تمام Containerهای متصل به Volume را بررسی کن (`docker ps -a --filter volume=<name>`).
2. نام دقیق Volume و پروژه مالک آن (`com.docker.compose.project` یا Label اختصاصی) را مشخص کن.
3. Mountpoint و اطلاعات موجود را بررسی کن (`docker volume inspect <name>`).
4. دقیقاً توضیح بده حذف آن چه داده‌هایی را برای همیشه از بین می‌برد.
5. پیش از حذف، روش Backup ارائه بده (مثلاً `mysqldump` یا آرشیو `tar`).
6. نام دقیق منبع هدف را صریح اعلام کن.
7. تا دریافت **تأیید صریح برای همان منبع مشخص** هیچ دستوری اجرا نکن.

نمونه پیام تأیید استاندارد:

```text
این عملیات Volume زیر را حذف می‌کند:

wp-lab_db_data

این Volume شامل اطلاعات دیتابیس پروژه است (162.5 MB).
در حال حاضر Container فعالی به آن متصل نیست، اما داده‌ها همچنان روی دیسک قرار دارند.

آیا اجازه حذف همین Volume را می‌دهی؟
```

> پاسخ‌های کلی مثل «ادامه بده» یا «اوکی» **مجوز حذف منابع نامشخص نیستند**.

---

## 4. دسته‌بندی عملیات Docker

### الف) عملیات امن (Safe Operations)

به‌صورت پیش‌فرض مجاز هستند (اما همچنان باید اثرشان روی سایر پروژه‌ها بررسی شود):

- `docker ps` / `docker ps -a`
- `docker images`
- `docker volume ls`
- `docker network ls`
- `docker inspect`
- `docker logs`
- `docker stats --no-stream`
- `docker system df`
- `docker compose config`
- `docker compose ps`
- `docker compose logs`
- `docker compose up`
- `docker compose stop`
- `docker compose start`
- `docker compose restart`

### ب) عملیات نیازمند احتیاط (Caution Operations)

قبل از اجرا، اثر آن‌ها روی سرویس‌ها و پروژه‌های دیگر باید بررسی و گزارش شود:

- `docker compose down` (بدون `-v`)
- `docker image rm` / `docker rmi`
- `docker container rm`
- `docker network rm`
- `docker builder prune`
- تغییر Tag Imageهای مشترک
- Build مجدد Imageهای مشترک (ممکن است روی چند پروژه اثر بگذارد)

### پ) عملیات مخرب (Destructive Operations)

هرگونه حذف دائمی داده، Volume، دیتابیس، فایل پروژه یا منابع مشترک.

اجرا **فقط با تأیید صریح و موردی کاربر** مجاز است.

---

## 5. قوانین مالکیت و Labelها

هیچ‌وقت صرفاً با تطبیق بخشی از نام (Substring matching) مالکیت یک منبع را قطعی فرض نکن.

تشخیص مالکیت DockerLab باید بر پایه Label باشد:

- `org.dockerlab.managed=true` (Label فعلی Imageهای PHP DockerLab)
- `com.dockerlab.managed=true` (Label استاندارد آینده برای سرویس‌های جدید DockerLab)
- `com.dockerlab.component=<component>` / `org.dockerlab.component=<component>`
- `com.docker.compose.project=<project>` (Labelهای استاندارد Docker Compose)

---

## 6. قوانین سیستم Clean

- حالت پیش‌فرض اسکریپت `infrastructure/php/scripts/clean.sh` همیشه **Dry Run** است و هیچ چیزی را حذف نمی‌کند.
- حذف واقعی فقط با Flag صریح `--execute` و انتخاب Scope مشخص (`--stale` یا `--images`) انجام می‌شود.
- Volumeها، دیتابیس‌ها، Networkها و Imageهای خارج از DockerLab **هرگز** توسط `clean.sh` حذف نمی‌شوند.
- هیچ دستور Prune سراسری روی Docker در اسکریپت‌های پروژه استفاده نمی‌شود.
