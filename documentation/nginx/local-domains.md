# دامنه‌های محلی (Local Domains)

## قرارداد نام‌گذاری پیشنهادی

از پسوند **`.local`** یا **`.test`** استفاده کنید (توصیه استاندارد RFC 2606 برای توسعه: **`.test`**، چون `.local` ممکن است در برخی شبکه‌ها با mDNS تداخل داشته باشد؛ هر دو در Nginx کار می‌کنند):

```text
lycanstore.local  /  lycanstore.test
ariyaprint.local  /  ariyaprint.test
myproject.local   /  myproject.test
```

## نحوه مدیریت در Windows 11 + WSL2

> **قانون ایمنی:** فایل `hosts` ویندوز بدون تأیید صریح کاربر تغییر داده نمی‌شود.

برای بازکردن دامنه‌ها در مرورگر ویندوز، پس از تأیید خودتان می‌توانید خطوط زیر را به فایل `C:\Windows\System32\drivers\etc\hosts` (با دسترسی Administrator) اضافه کنید:

```text
127.0.0.1  lycanstore.local
127.0.0.1  ariyaprint.local
```

اگر Nginx روی پورت پیش‌فرض `8088` اجرا می‌شود، آدرس در مرورگر `http://lycanstore.local:8088` خواهد بود (یا پس از آزادسازی پورت `80` و تنظیم `NGINX_HTTP_PORT=80` در `.env`، بدون شماره پورت).

برای تست بدون دست‌کاری `hosts`:

```bash
curl -H "Host: lycanstore.local" http://127.0.0.1:8088/
```
