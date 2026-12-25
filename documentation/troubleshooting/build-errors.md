# Troubleshooting Build Errors

[English](#english) | [فارسی](#فارسی)

---

# English

- **Image build failure:** Inspect the build logs; use `--no-cache` for a clean profile rebuild.
- **PHP extension build failure:** Compare the extension version in `manifests/extensions.json` against the target PHP version.
- **Composer errors:** Diagnose with `docker run --rm --entrypoint composer dockerlab/php:8.5-base diagnose`.
- **`CRLF` errors in WSL:** Convert line endings to `LF` using `sed -i 's/\r$//' ...`.

---

<div dir="rtl" align="right">

# فارسی

- **Image Build Failure:** لاگ Build را بررسی کنید؛ برای شروع تمیز یک Profile از `--no-cache` استفاده کنید.
- **PHP Extension Build Failure:** نسخه Extension در `manifests/extensions.json` را با نسخه PHP مقایسه کنید.
- **Composer errors:** با `docker run --rm --entrypoint composer dockerlab/php:8.5-base diagnose` علت را بررسی کنید.
- **خطای `CRLF` در WSL:** خط‌پایان را با `sed -i 's/\r$//' ...` به `LF` تبدیل کنید.

</div>
