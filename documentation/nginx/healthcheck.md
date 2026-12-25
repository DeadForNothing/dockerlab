# Healthcheck و Monitoring در Nginx

## Healthcheck سبک داخلی

فایل `conf.d/00-default-health.conf` مسیر `/healthz` را روی `127.0.0.1` با پاسخ `200 ok` ارائه می‌دهد (بدون ثبت در access log). Healthcheck داخل Dockerfile و Compose با `wget` داخلی Alpine آن را بررسی می‌کند.

## دستورات بررسی روزمره

```bash
# وضعیت سلامت کانتینر و پورت‌ها
docker ps --filter label=com.dockerlab.component=nginx
docker inspect dockerlab-nginx --format '{{.State.Health.Status}}'

# بررسی کانفیگ
docker exec dockerlab-nginx nginx -t
docker exec dockerlab-nginx nginx -T
docker exec dockerlab-nginx nginx -v

# مشاهده Access و Error Log
docker logs --tail 100 dockerlab-nginx
docker exec dockerlab-nginx tail -n 50 /var/log/nginx/<site>.error.log

# پایش مصرف RAM و CPU
docker stats --no-stream dockerlab-nginx

# تست مستقیم اتصال FastCGI به PHP-FPM از داخل شبکه
docker exec dockerlab-nginx curl -sI -H "Host: site-a.local" http://127.0.0.1/
```
