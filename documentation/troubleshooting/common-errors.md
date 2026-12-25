# Common Docker Errors

[English](#english) | [فارسی](#فارسی)

---

# English

- **Docker daemon unavailable:** Verify Docker Desktop is running and WSL integration for `Ubuntu-24.04` is enabled (`docker info`).
- **Container exits immediately:** Inspect the exit reason with `docker logs <name>` and `docker inspect <name> --format '{{.State.ExitCode}} {{.State.Error}}'`.
- **Permission errors on bind mounts:** Check file ownership inside WSL using `ls -la`.
- **Volume mount problems:** Match the volume name against `docker volume ls` and `docker compose config`.

---

<div dir="rtl" align="right">

# فارسی

- **Docker Daemon unavailable:** مطمئن شوید Docker Desktop در حال اجراست و Integration مربوط به `Ubuntu-24.04` فعال است (`docker info`).
- **Container exits immediately:** با `docker logs <name>` و `docker inspect <name> --format '{{.State.ExitCode}} {{.State.Error}}'` علت خروج را ببینید.
- **Permission errors روی Bind Mount:** مالکیت فایل‌ها داخل WSL را با `ls -la` بررسی کنید.
- **Volume mount problems:** نام Volume را با `docker volume ls` و `docker compose config` مطابقت دهید.

</div>
