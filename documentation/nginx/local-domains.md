# Local Domains (Nginx)

[English](#english) | [فارسی](#فارسی)

---

# English

## Recommended Naming Convention

Use **`.local`** or **`.test`** (RFC 2606 recommends **`.test`** for development since `.local` can conflict with mDNS on some networks; both work in Nginx):

```text
my-site.local  /  my-site.test
ariyaprint.local  /  ariyaprint.test
myproject.local   /  myproject.test
```

## Managing on Windows 11 + WSL2

> **Safety rule:** The Windows `hosts` file is never modified without explicit user approval.

To open local domains in a Windows browser, add these entries to `C:\Windows\System32\drivers\etc\hosts` (as Administrator) yourself:

```text
127.0.0.1  my-site.local
127.0.0.1  ariyaprint.local
```

When Nginx runs on the default port `8088`, visit `http://my-site.local:8088` (or without a port once port `80` is free and `NGINX_HTTP_PORT=80` is set in `.env`).

To test without editing `hosts`:

```bash
curl -H "Host: my-site.local" http://127.0.0.1:8088/
```

---

<div dir="rtl" align="right">

# فارسی

## قرارداد نام‌گذاری پیشنهادی

از پسوند **`.local`** یا **`.test`** استفاده کنید (توصیه استاندارد RFC 2606 برای توسعه: **`.test`**، چون `.local` ممکن است در برخی شبکه‌ها با mDNS تداخل داشته باشد؛ هر دو در Nginx کار می‌کنند):

```text
my-site.local  /  my-site.test
ariyaprint.local  /  ariyaprint.test
myproject.local   /  myproject.test
```

## نحوه مدیریت در Windows 11 + WSL2

> **قانون ایمنی:** فایل `hosts` ویندوز بدون تأیید صریح کاربر تغییر داده نمی‌شود.

برای بازکردن دامنه‌ها در مرورگر ویندوز، پس از تأیید خودتان می‌توانید خطوط زیر را به فایل `C:\Windows\System32\drivers\etc\hosts` (با دسترسی Administrator) اضافه کنید:

```text
127.0.0.1  my-site.local
127.0.0.1  ariyaprint.local
```

اگر Nginx روی پورت پیش‌فرض `8088` اجرا می‌شود، آدرس در مرورگر `http://my-site.local:8088` خواهد بود (یا پس از آزادسازی پورت `80` و تنظیم `NGINX_HTTP_PORT=80` در `.env`، بدون شماره پورت).

برای تست بدون دست‌کاری `hosts`:

```bash
curl -H "Host: my-site.local" http://127.0.0.1:8088/
```

</div>
