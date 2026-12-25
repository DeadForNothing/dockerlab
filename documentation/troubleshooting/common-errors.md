# خطاهای رایج Docker

- **Docker Daemon unavailable:** مطمئن شوید Docker Desktop در حال اجراست و Integration مربوط به `Ubuntu-24.04` فعال است (`docker info`).
- **Container exits immediately:** با `docker logs <name>` و `docker inspect <name> --format '{{.State.ExitCode}} {{.State.Error}}'` علت خروج را ببینید.
- **Permission errors روی Bind Mount:** مالکیت فایل‌ها داخل WSL را با `ls -la` بررسی کنید.
- **Volume mount problems:** نام Volume را با `docker volume ls` و `docker compose config` مطابقت دهید.
