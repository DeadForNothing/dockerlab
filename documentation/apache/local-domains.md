# Local Domains (Apache)

[English](#english) | [فارسی](#فارسی)

---

# English

As with Nginx, you can test domains via the `Host` header without modifying the Windows `hosts` file:

```bash
curl -H "Host: site-a.local" http://127.0.0.1:8082/
```

To open the domain in a Windows browser, add the following line to `C:\Windows\System32\drivers\etc\hosts` yourself (after explicit confirmation):

```text
127.0.0.1  site-a.local
```

> DockerLab and Antigravity never modify the Windows `hosts` file without explicit user approval.

---

<div dir="rtl" align="right">

# فارسی

همانند Nginx، بدون دست‌کاری فایل `hosts` ویندوز می‌توانید با هدر `Host` تست کنید:

```bash
curl -H "Host: site-a.local" http://127.0.0.1:8082/
```

در صورت تمایل به بازکردن در مرورگر ویندوز، با تأیید خودتان خط زیر را به `C:\Windows\System32\drivers\etc\hosts` اضافه کنید:

```text
127.0.0.1  site-a.local
```

> فایل `hosts` ویندوز توسط DockerLab یا Antigravity بدون تأیید صریح تغییر داده نمی‌شود.

</div>
