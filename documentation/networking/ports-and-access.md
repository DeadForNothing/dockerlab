# Ports and `localhost` Access

[English](#english) | [فارسی](#فارسی)

---

# English

## Recommended Port Mapping Pattern

To prevent exposing development services to external networks, DockerLab binds ports to `127.0.0.1` (matching [infrastructure/nginx/docker-compose.yml](../../infrastructure/nginx/docker-compose.yml)):

```yaml
ports:
  - "127.0.0.1:8088:80"   # Nginx HTTP (80 and 8080 are occupied in WSL)
  - "127.0.0.1:8443:443"  # Nginx HTTPS (ready for mkcert)
```

Reserved port recommendations for future services:
- `8088` / `8443`: Standalone Nginx
- `8082` / `8444` (or other free ports): Standalone Apache in Phase 3
- `8091`: phpMyAdmin (when enabled in future phases)

PHP-FPM listens on port `9000` inside the Docker network and usually does not need to be published on the host.

## Detecting Port Conflicts

```bash
# In WSL
ss -tulpn | grep :8081

# In Windows PowerShell
netstat -ano | findstr :8081
```

---

<div dir="rtl" align="right">

# فارسی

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

</div>
