# عیب‌یابی خطاهای Build

- **Image Build Failure:** لاگ Build را بررسی کنید؛ برای شروع تمیز یک Profile از `--no-cache` استفاده کنید.
- **PHP Extension Build Failure:** نسخه Extension در `manifests/extensions.json` را با نسخه PHP مقایسه کنید.
- **Composer errors:** با `docker run --rm --entrypoint composer dockerlab/php:8.5-base diagnose` علت را بررسی کنید.
- **خطای `CRLF` در WSL:** خط‌پایان را با `sed -i 's/\r$//' ...` به `LF` تبدیل کنید.
