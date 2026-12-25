# Troubleshooting PHP Errors in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

## 1. PECL Compilation Failures on Newer PHP Versions
Pinned versions in `manifests/extensions.json` were selected from live PECL checks (`redis 6.4.0`, `imagick 3.8.1`, `xdebug 3.5.3`). When changing PHP or PECL versions, verify compatibility on `pecl.php.net`, update the manifest, and rebuild with `--no-cache`.

## 2. `opcache` Error on PHP 8.5
In PHP 8.5, `Zend OPcache` is built into core. `Dockerfile` guards installation with `if ! php -m | grep -qi '^Zend OPcache$'` to prevent build failures.

## 3. Image Continues to Report `STALE`
Compare the expected and actual hashes with:

```bash
./scripts/resolve-profile.sh 8.5 redis
./scripts/inspect-image.sh 8.5 redis
```

## 4. `\r` Line Ending Errors in WSL Scripts
```bash
sed -i 's/\r$//' infrastructure/php/scripts/*.sh infrastructure/php/extensions/*.sh
chmod +x infrastructure/php/scripts/*.sh infrastructure/php/extensions/*.sh
```

## 5. Xdebug Does Not Connect
The default is `xdebug.mode = off`. Set the following environment variable in Compose:

```yaml
environment:
  XDEBUG_MODE: "debug,develop"
```

---

<div dir="rtl" align="right">

# فارسی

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

</div>
