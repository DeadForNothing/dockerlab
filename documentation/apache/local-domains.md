# دامنه‌های محلی (Local Domains)

همانند Nginx، بدون دست‌کاری فایل `hosts` ویندوز می‌توانید با هدر `Host` تست کنید:

```bash
curl -H "Host: site-a.local" http://127.0.0.1:8082/
```

در صورت تمایل به بازکردن در مرورگر ویندوز، با تأیید خودتان خط زیر را به `C:\Windows\System32\drivers\etc\hosts` اضافه کنید:

```text
127.0.0.1  site-a.local
```

> فایل `hosts` ویندوز توسط DockerLab یا Antigravity بدون تأیید صریح تغییر داده نمی‌شود.
