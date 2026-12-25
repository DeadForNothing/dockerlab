# Healthcheck و Monitoring در Apache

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
