# DockerLab Agent Guidelines (`AGENTS.md`)

[English](#english) | [فارسی](#فارسی)

---

# English

This document defines mandatory operational rules for AI coding assistants working inside `~/DockerLab`. See also [DOCKER_SAFETY.md](./DOCKER_SAFETY.md) and [SECURITY.md](./SECURITY.md).

## 15 Mandatory Rules

1. **Inspect before acting:** Check `docker ps -a`, `docker images`, `docker volume ls`, and `docker network ls` before any mutation.
2. **Read Compose files first:** Inspect `compose.yml`, overlays, and active profiles before running Compose commands.
3. **Inspect container data:** Before removing any container, verify whether it holds important mounts or state.
4. **Never delete volumes without explicit approval:** Even if no active container is attached.
5. **No `down -v`:** Never execute `docker compose down -v`.
6. **No `volume prune` / `system prune --volumes`:** Strictly forbidden.
7. **No destructive broad cleanups to fix an error.**
8. **Preserve shared resources:** Shared runtime images, `dockerlab-services`, and shared DB/cache volumes do not belong to a single project.
9. **Check consumers before rebuilding:** Check active/archived projects before rebuilding shared `dockerlab/php:*` images.
10. **Default to dry-run:** Cleanup commands (`dev clean`, `./scripts/clean.sh`) always default to `--dry-run`.
11. **Capture baseline state:** Record container IDs and `StartedAt` before risky operations.
12. **Never expose secrets:** Never commit or print real credentials, tokens, `APP_KEY`, `APP_SECRET`, or DB passwords.
13. **Explain destructive actions first:** State exact target resource and impact, propose a backup, and wait for explicit approval.
14. **Err on the side of caution:** If ownership or impact is unclear, do not delete.
15. **Report clearly:** Summarize actual command results, affected resources, and any remaining items.

## Explicit Confirmation & MCP Policy
- Destructive confirmation must name the exact resource (vague replies like "go ahead" never authorize volume/DB deletion).
- Prefer read-only MCP tools (`dockerlab-docker-ro`) by default.
- Keep shell scripts and Dockerfiles with `LF` line endings and executable bits (`+x`).
- Run real verification tests before claiming completion.

---

<div dir="rtl" align="right">

# فارسی

این فایل مرجع اجباری دستیارهای هوش مصنوعی هنگام کار روی `~/DockerLab` است. قوانین کامل ایمنی در [DOCKER_SAFETY.md](./DOCKER_SAFETY.md) و [SECURITY.md](./SECURITY.md) قرار دارند.

## قوانین ۱۵گانه اجباری

1. **بررسی قبل از اقدام:** پیش از هر عملیات وضعیت `docker ps -a`، `docker images`، `docker volume ls` و `docker network ls` را چک کنید.
2. **بررسی Compose:** پیش از اجرای دستورات Compose، فایل `compose.yml` و پروفایل‌های فعال را کامل بخوانید.
3. **بررسی داده‌های Container:** پیش از حذف هر کانتینر وجود داده یا Mount حساس را بررسی کنید.
4. **ممنوعیت حذف Volume بدون تأیید صریح:** حتی اگر کانتینری به آن متصل نباشد.
5. **ممنوعیت `down -v`.**
6. **ممنوعیت `docker volume prune` و `docker system prune --volumes`.**
7. **عدم پاک‌سازی گسترده برای رفع یک خطا.**
8. **حفظ منابع مشترک:** ایمیج‌های پایه، شبکه `dockerlab-services` و Volumeهای مشترک متعلق به یک پروژه تنها نیستند.
9. **بررسی مصرف‌کننده‌ها پیش از Rebuild ایمیج‌های مشترک (`dockerlab/php:*`).**
10. **پیش‌فرض Dry-run:** دستورات پاک‌سازی (`dev clean` و `clean.sh`) همیشه پیش‌فرض `--dry-run` هستند.
11. **ثبت وضعیت پایه پیش از تغییرات حساس.**
12. **ممنوعیت افشا یا Commit کردن Secret واقعی.**
13. **توضیح دقیق و پیشنهاد Backup پیش از هر عملیات مخرب.**
14. **احتیاط در ابهام:** در صورت نامشخص بودن مالکیت، حذف نکنید.
15. **گزارش پایانی شفاف از نتایج واقعی و منابع تحت‌تأثیر.**

## سیاست تأیید صریح و MCP

- تأیید عملیات مخرب باید نام دقیق منبع را دربر داشته باشد (پاسخ‌های مبهم مجوز حذف نیستند).
- در حالت پیش‌فرض از ابزارهای Read-only (`dockerlab-docker-ro`) استفاده کنید.
- تمام اسکریپت‌های `.sh` و Dockerfileها باید خط‌پایان `LF` و مجوز `+x` داشته باشند.

</div>
