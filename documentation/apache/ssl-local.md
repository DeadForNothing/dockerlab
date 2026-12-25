# HTTPS محلی (SSL و `mkcert`) در Apache

- ماژول‌های `mod_ssl`، `mod_socache_shmcb` و `mod_http2` فعال هستند و `config/ssl.conf` پروتکل‌های قدیمی (`SSLv3`, `TLSv1`, `TLSv1.1`) را غیرفعال می‌کند.
- هیچ کلید خصوصی یا گواهی داخل Image یا Git ذخیره نمی‌شود (`ssl/*.key`, `*.pem`, `*.crt` در `.gitignore` هستند).
- پس از تولید گواهی با `mkcert` در پوشه `infrastructure/apache/ssl/`، بلوک `<VirtualHost *:443>` داخل `templates/php-site.conf.template` را فعال و `httpd -t && httpd -k graceful` اجرا کنید.
- Trust Store سیستم‌عامل بدون تأیید صریح شما تغییر داده نمی‌شود.
