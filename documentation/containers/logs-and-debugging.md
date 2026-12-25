# مشاهده Logs و Debugging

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

با استفاده از MCP فقط-خواندنی `dockerlab-docker-ro` نیز می‌توانید ابزار `docker_container_logs` (تا سقف 500 خط) و `docker_inspect` را بدون دسترسی تغییردهنده اجرا کنید.
