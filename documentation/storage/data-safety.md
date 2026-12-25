# Data Safety in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

Operational summary of [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md):

1. **Never** assume a volume with `LINKS = 0` is unused.
2. **Never** run `down -v`, `volume rm`, `volume prune`, `system prune --volumes`, `system prune -a`, `rm -v`, `container prune`, or `system prune` without explicit, case-by-case user confirmation.
3. Before deleting any volume: inspect attached containers, owning project, mountpoint, deletion impact, provide a backup option, and obtain explicit confirmation for that exact volume name.
4. Identify resource ownership strictly by **labels** (`org.dockerlab.managed=true`, `com.dockerlab.managed=true`, `com.docker.compose.project`), never by partial name matching.

---

<div dir="rtl" align="right">

# فارسی

این صفحه خلاصه اجرایی [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) است:

1. **هرگز** فرض نکنید Volume با `LINKS = 0` بلااستفاده است.
2. **هرگز** بدون تأیید صریح، موردی و مشخص کاربر دستورات `down -v`، `volume rm`، `volume prune`، `system prune --volumes`، `system prune -a`، `rm -v`، `container prune` یا `system prune` را اجرا نکنید.
3. پیش از هر حذف Volume: بررسی Containerهای متصل، پروژه مالک، Mountpoint، اثر حذف، ارائه راهکار Backup و دریافت تأیید مشخص برای همان نام Volume.
4. مالکیت منابع را فقط با **Label** (`org.dockerlab.managed=true`، `com.dockerlab.managed=true`، `com.docker.compose.project`) تشخیص دهید؛ نه با تطبیق بخشی از نام.

</div>
