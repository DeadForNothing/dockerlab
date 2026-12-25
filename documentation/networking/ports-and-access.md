# Portها و دسترسی localhost

## الگوی پیشنهادی Port Mapping

در DockerLab برای جلوگیری از بازشدن سرویس‌های توسعه روی شبکه بیرونی، پورت‌ها را روی `127.0.0.1` Bind می‌کنیم (مطابق [infrastructure/nginx/docker-compose.yml](../../infrastructure/nginx/docker-compose.yml)):

```yaml
ports:
  - "127.0.0.1:8088:80"   # Nginx HTTP (80 و 8080 در WSL اشغال هستند)
  - "127.0.0.1:8443:443"  # Nginx HTTPS (آماده برای mkcert)
```

پورت‌های پیشنهادی رزرو برای آینده:
- `8088` / `8443`: Nginx مستقل
- `8082` / `8444` (یا پورت‌های آزاد دیگر): Apache مستقل در Phase 3
- `8091`: phpMyAdmin (در صورت فعال‌سازی در فازهای آینده)

PHP-FPM به پورت `9000` داخل شبکه Docker گوش می‌دهد و معمولاً نیاز به Publish روی هاست ندارد.

## تشخیص تداخل پورت (Port Conflict)

```bash
# در WSL
ss -tulpn | grep :8081

# در Windows PowerShell
netstat -ano | findstr :8081
```
