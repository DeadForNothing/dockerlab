# Logs and Debugging

[English](#english) | [فارسی](#فارسی)

---

# English

Commands for inspecting container logs, Compose service logs, and container exit reasons (`ExitCode` and `OOMKilled`).

```bash
# Last 100 log lines
docker logs --tail 100 <container>

# Follow logs live
docker logs -f --tail 50 <container>

# Logs for a Compose project
docker compose logs -f --tail 100

# Inspect why a container exited (Exit Code and OOMKilled)
docker inspect <container> --format 'Status={{.State.Status}} ExitCode={{.State.ExitCode}} OOM={{.State.OOMKilled}} Error={{.State.Error}}'
```

With the `v2.0.0` CLI, you can also view project logs via `dev logs <name> [service] [--tail 50]`.

Using the read-only `dockerlab-docker-ro` MCP server, you can also run `docker_container_logs` (capped at 500 lines) and `docker_inspect` without mutating access.

---

<div dir="rtl" align="right">

# فارسی

دستورات بررسی لاگ‌های Container، سرویس‌های Compose و علت خروج (`ExitCode` و `OOMKilled`):

```bash
# ۱۰۰ خط آخر لاگ
docker logs --tail 100 <container>

# دنبال‌کردن زنده لاگ‌ها
docker logs -f --tail 50 <container>

# لاگ‌های یک پروژه Compose
docker compose logs -f --tail 100

# بررسی علت خروج یک Container (Exit Code و OOMKilled)
docker inspect <container> --format 'Status={{.State.Status}} ExitCode={{.State.ExitCode}} OOM={{.State.OOMKilled}} Error={{.State.Error}}'
```

در نسخه `v2.0.0` ابزار CLI، همچنین می‌توانید لاگ‌های پروژه را با `dev logs <name> [service] [--tail 50]` مشاهده کنید.

با استفاده از MCP فقط-خواندنی `dockerlab-docker-ro` نیز می‌توانید ابزار `docker_container_logs` (تا سقف 500 خط) و `docker_inspect` را بدون دسترسی تغییردهنده اجرا کنید.

</div>
