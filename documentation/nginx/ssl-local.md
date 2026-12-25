# HTTPS محلی (SSL در محیط توسعه)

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
   mkcert -cert-file lycanstore.pem -key-file lycanstore-key.pem lycanstore.local "*.lycanstore.local"
   ```
3. کلید خصوصی (`*-key.pem`) **هرگز** نباید در Git یا داخل Docker Image قرار بگیرد (فقط `:ro` مانت شود).
4. در Virtual Host پروژه، خطوط `listen 443 ssl;`, `ssl_certificate`, `ssl_certificate_key` و `include /etc/nginx/dockerlab/snippets/ssl-params.conf;` را از حالت کامنت خارج کنید.
5. بررسی و Reload:
   ```bash
   docker exec dockerlab-nginx nginx -t && docker exec dockerlab-nginx nginx -s reload
   ```

## تمدید و جایگزینی

پس از انقضای گواهی، فایل‌های `.pem` جدید را جایگزین کنید و فقط `docker exec dockerlab-nginx nginx -s reload` اجرا کنید.
