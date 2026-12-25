# Apache Healthcheck & Monitoring

[English](#english) | [فارسی](#فارسی)

---

# English

```bash
# Healthcheck status
docker inspect dockerlab-apache --format '{{.State.Health.Status}}'

# Inspect config, virtual hosts, loaded modules, and compile settings
docker exec dockerlab-apache httpd -v
docker exec dockerlab-apache httpd -t
docker exec dockerlab-apache httpd -S
docker exec dockerlab-apache httpd -M
docker exec dockerlab-apache httpd -V

# View logs and resource usage
docker logs --tail 100 dockerlab-apache
docker stats --no-stream dockerlab-apache
```

---

<div dir="rtl" align="right">

# فارسی

```bash
# وضعیت Healthcheck
docker inspect dockerlab-apache --format '{{.State.Health.Status}}'

# بررسی کانفیگ، Virtual Hostها، ماژول‌ها و تنظیمات کامپایل
docker exec dockerlab-apache httpd -v
docker exec dockerlab-apache httpd -t
docker exec dockerlab-apache httpd -S
docker exec dockerlab-apache httpd -M
docker exec dockerlab-apache httpd -V

# مشاهده لاگ‌ها و مصرف منابع
docker logs --tail 100 dockerlab-apache
docker stats --no-stream dockerlab-apache
```

</div>
