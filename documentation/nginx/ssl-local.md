# Local HTTPS (SSL for Development)

[English](#english) | [فارسی](#فارسی)

---

# English

## Option Comparison (Windows 11 + WSL2 + Docker Desktop)

| Option | Trusted by Windows Browser | Maintenance | Recommendation |
| --- | --- | --- | --- |
| **`mkcert`** | Yes (local CA) | Very easy | **Primary recommendation** |
| Self-signed (`openssl`) | No (browser warning) | Moderate | Temporary tests only |
| Manual custom CA | Requires manual setup | Low | Unnecessary |

> **Safety rule:** No certificates or OS trust stores are modified without your explicit approval.

## Setup (When Ready to Enable)

1. Install `mkcert` on Windows (for example `winget install FiloSottile.mkcert`) and optionally run `mkcert -install` with your approval.
2. Generate local domain certs in `infrastructure/nginx/ssl/` (gitignored):
   ```powershell
   mkcert -cert-file my-site.pem -key-file my-site-key.pem my-site.local "*.my-site.local"
   ```
3. **Never** commit private keys (`*-key.pem`) to Git or bake them into Docker images (mount `:ro` only).
4. In the project virtual host, uncomment `listen 443 ssl;`, `ssl_certificate`, `ssl_certificate_key`, and `include /etc/nginx/dockerlab/snippets/ssl-params.conf;`.
5. Validate and reload:
   ```bash
   docker exec dockerlab-nginx nginx -t && docker exec dockerlab-nginx nginx -s reload
   ```

## Renewal & Replacement

When a certificate expires, replace the `.pem` files and run `docker exec dockerlab-nginx nginx -s reload`.

---

<div dir="rtl" align="right">

# فارسی

## مقایسه گزینه‌ها برای Windows 11 + WSL2 + Docker Desktop

| گزینه | اعتماد مرورگر ویندوز | سادگی نگهداری | پیشنهاد |
| --- | --- | --- | --- |
| **`mkcert`** | بله (CA محلی) | بسیار بالا | **پیشنهاد اصلی** |
| Self-Signed (`openssl`) | خیر (هشدار مرورگر) | متوسط | فقط تست موقت |
| CA اختصاصی دستی | نیازمند پیکربندی دستی | پایین | غیرضروری |

> **قانون ایمنی:** در این فاز هیچ Certificate یا Trust Store سیستم‌عامل بدون تأیید شما تغییر داده نشده است.

## روش راه‌اندازی (زمانی که آماده فعال‌سازی باشید)

1. نصب `mkcert` روی ویندوز (مثلاً `winget install FiloSottile.mkcert`) و اجرای اختیاری `mkcert -install` با تأیید خودتان.
2. تولید گواهی برای دامنه محلی داخل پوشه `infrastructure/nginx/ssl/` (این پوشه در `.gitignore` است):
   ```powershell
   mkcert -cert-file my-site.pem -key-file my-site-key.pem my-site.local "*.my-site.local"
   ```
3. کلید خصوصی (`*-key.pem`) **هرگز** نباید در Git یا داخل Docker Image قرار بگیرد (فقط `:ro` مانت شود).
4. در Virtual Host پروژه، خطوط `listen 443 ssl;`، `ssl_certificate`، `ssl_certificate_key` و `include /etc/nginx/dockerlab/snippets/ssl-params.conf;` را از حالت کامنت خارج کنید.
5. بررسی و Reload:
   ```bash
   docker exec dockerlab-nginx nginx -t && docker exec dockerlab-nginx nginx -s reload
   ```

## تمدید و جایگزینی

پس از انقضای گواهی، فایل‌های `.pem` جدید را جایگزین کنید و فقط `docker exec dockerlab-nginx nginx -s reload` اجرا کنید.

</div>
