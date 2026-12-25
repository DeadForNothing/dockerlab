# Resource Monitoring (RAM and CPU)

[English](#english) | [فارسی](#فارسی)

---

# English

Quick commands to check container CPU/RAM usage and Docker disk consumption.

```bash
# One-shot snapshot without continuous streaming
docker stats --no-stream

# Live monitoring
docker stats

# Check disk usage (Images, Containers, Volumes, Build Cache)
docker system df
docker system df -v
```

Equivalent read-only tools in the `dockerlab-docker-ro` MCP server: `docker_stats` and `docker_system_df`.

---

<div dir="rtl" align="right">

# فارسی

دستورات پایش مصرف RAM، CPU و فضای دیسک Docker:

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

</div>
