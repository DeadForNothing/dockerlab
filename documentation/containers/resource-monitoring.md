# پایش منابع (RAM و CPU)

```bash
# Snapshot لحظه‌ای بدون استریم مداوم
docker stats --no-stream

# پایش زنده
docker stats

# بررسی مصرف دیسک (Images، Containers، Volumes، Build Cache)
docker system df
docker system df -v
```

ابزارهای معادل در سرور MCP `dockerlab-docker-ro`: `docker_stats` و `docker_system_df`.
