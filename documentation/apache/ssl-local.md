# Local HTTPS (SSL & `mkcert`) in Apache

[English](#english) | [فارسی](#فارسی)

---

# English

- `mod_ssl`, `mod_socache_shmcb`, and `mod_http2` are enabled, and `config/ssl.conf` disables legacy protocols (`SSLv3`, `TLSv1`, `TLSv1.1`).
- No private keys or certificates are stored inside the image or Git (`ssl/*.key`, `*.pem`, `*.crt` are in `.gitignore`).
- After generating a certificate with `mkcert` in `infrastructure/apache/ssl/`, uncomment the `<VirtualHost *:443>` block in `templates/php-site.conf.template` and run `httpd -t && httpd -k graceful`.
- The OS trust store is never modified without your explicit approval.

---

<div dir="rtl" align="right">

# فارسی

- ماژول‌های `mod_ssl`، `mod_socache_shmcb` و `mod_http2` فعال هستند و `config/ssl.conf` پروتکل‌های قدیمی (`SSLv3`, `TLSv1`, `TLSv1.1`) را غیرفعال می‌کند.
- هیچ کلید خصوصی یا گواهی داخل Image یا Git ذخیره نمی‌شود (`ssl/*.key`, `*.pem`, `*.crt` در `.gitignore` هستند).
- پس از تولید گواهی با `mkcert` در پوشه `infrastructure/apache/ssl/`، بلوک `<VirtualHost *:443>` داخل `templates/php-site.conf.template` را فعال و `httpd -t && httpd -k graceful` اجرا کنید.
- Trust Store سیستم‌عامل بدون تأیید صریح شما تغییر داده نمی‌شود.

</div>
