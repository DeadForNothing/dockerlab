# عیب‌یابی خطاهای PHP در DockerLab

## 1. خطای کامپایل PECL در نسخه‌های جدید PHP
نسخه‌های پین‌شده در `manifests/extensions.json` بر اساس بررسی زنده PECL انتخاب شده‌اند (`redis 6.4.0`, `imagick 3.8.1`, `xdebug 3.5.3`). در صورت تغییر نسخه PHP یا PECL، سازگاری را از `pecl.php.net` بررسی و پس از آپدیت Manifest با `--no-cache` بیلد کنید.

## 2. خطای `opcache` در PHP 8.5
در PHP 8.5 افزونه `Zend OPcache` به‌صورت built-in داخل Core است. `Dockerfile` از شرط `if ! php -m | grep -qi '^Zend OPcache$'` استفاده می‌کند تا خطای Build رخ ندهد.

## 3. Image همچنان `STALE` نشان داده می‌شود
با دستور زیر هش واقعی و موردانتظار را مقایسه کنید:

```bash
./scripts/resolve-profile.sh 8.5 redis
./scripts/inspect-image.sh 8.5 redis
```

## 4. خطای خط‌پایان `\r` در اسکریپت‌های داخل WSL
```bash
sed -i 's/\r$//' infrastructure/php/scripts/*.sh infrastructure/php/extensions/*.sh
chmod +x infrastructure/php/scripts/*.sh infrastructure/php/extensions/*.sh
```

## 5. Xdebug وصل نمی‌شود
پیش‌فرض `xdebug.mode = off` است. در Compose متغیر محیطی زیر را تنظیم کنید:

```yaml
environment:
  XDEBUG_MODE: "debug,develop"
```
