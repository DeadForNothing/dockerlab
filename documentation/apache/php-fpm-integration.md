# Connecting Apache to PHP-FPM (8.3, 8.4 & 8.5)

[English](#english) | [فارسی](#فارسی)

---

# English

Apache connects to PHP-FPM containers (internal port `9000`) via `mod_proxy` and `mod_proxy_fcgi` with **no hardcoded IPs**:

```apache
ProxyErrorOverride Off
<Proxy "fcgi://${PHP_FPM_HOST}:${PHP_FPM_PORT}">
    ProxySet disablereuse=on connectiontimeout=15 timeout=120
</Proxy>

<Directory "${DOCUMENT_ROOT}">
    Options -Indexes +FollowSymLinks
    AllowOverride All
    Require all granted

    <FilesMatch "\.php$">
        <If "-f %{REQUEST_FILENAME}">
            SetHandler "proxy:fcgi://${PHP_FPM_HOST}:${PHP_FPM_PORT}"
        </If>
    </FilesMatch>
</Directory>
```

## Key Implementation Details

- **`disablereuse=on`:** Prevents Apache's worker pool from caching stale connections/IPs so Docker internal DNS (`127.0.0.11`) is re-resolved when a PHP-FPM container restarts or is recreated.
- **Independent startup:** Because `SetHandler` sits inside `<FilesMatch>` (instead of static `ProxyPass`), a stopped PHP-FPM container does not block Apache from starting; only that site returns an upstream error (`500` on DNS failure or `503` on refused TCP connection).
- **`PATH_INFO` and `SCRIPT_FILENAME`:** Apache matches `<FilesMatch "\.php$">` against the script filename (excluding `PATH_INFO`), so `/index.php/hello/world` runs naturally with `PATH_INFO=/hello/world`.
- **HTTPS detection:** `SetEnvIf X-Forwarded-Proto "^https$" HTTPS=on` forwards HTTPS state to PHP.
- **Matching mount paths:** `DocumentRoot` in Apache and the project path inside PHP-FPM must be identical.

---

<div dir="rtl" align="right">

# فارسی

Apache از طریق `mod_proxy` و `mod_proxy_fcgi` و **بدون IP ثابت** به کانتینرهای PHP-FPM (پورت داخلی `9000`) متصل می‌شود:

```apache
ProxyErrorOverride Off
<Proxy "fcgi://${PHP_FPM_HOST}:${PHP_FPM_PORT}">
    ProxySet disablereuse=on connectiontimeout=15 timeout=120
</Proxy>

<Directory "${DOCUMENT_ROOT}">
    Options -Indexes +FollowSymLinks
    AllowOverride All
    Require all granted

    <FilesMatch "\.php$">
        <If "-f %{REQUEST_FILENAME}">
            SetHandler "proxy:fcgi://${PHP_FPM_HOST}:${PHP_FPM_PORT}"
        </If>
    </FilesMatch>
</Directory>
```

## نکات کلیدی پیاده‌سازی

- **`disablereuse=on`:** مانع کش شدن اتصال/IP قدیمی در Worker Pool آپاچی می‌شود تا هنگام Restart یا بازسازی کانتینر PHP-FPM، DNS داخلی Docker (`127.0.0.11`) دوباره Resolve شود.
- **Startup مستقل:** چون از `SetHandler` داخل `<FilesMatch>` استفاده شده (نه `ProxyPass` استاتیک)، توقف یکی از PHP-FPMها مانع بالآمدن Apache نمی‌شود و فقط همان سایت خطای Upstream (`500` در شکست DNS یا `503` در رد اتصال TCP) می‌گیرد.
- **`PATH_INFO` و `SCRIPT_FILENAME`:** در Apache، `<FilesMatch "\.php$">` روی نام فایل اصلی (بدون `PATH_INFO`) اعمال می‌شود، بنابراین `/index.php/hello/world` به‌صورت طبیعی اجرا و `PATH_INFO=/hello/world` منتقل می‌شود.
- **تشخیص HTTPS:** با `SetEnvIf X-Forwarded-Proto "^https$" HTTPS=on` وضعیت HTTPS به PHP منتقل می‌شود.
- **مسیر Mount یکسان:** `DocumentRoot` در Apache و مسیر پروژه در PHP-FPM باید کاملاً یکسان باشند.

</div>
