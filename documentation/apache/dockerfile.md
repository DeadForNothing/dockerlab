# بررسی Dockerfile و Manifest

- **Base Image پین‌شده (بدون `latest`):** `httpd:2.4.72-alpine` (`sha256:5f1037c652aeef1cba075073b478cccb3427c3926acf939f838f3eba33425b34`)
- **Tag خروجی:** `dockerlab/apache:stable`
- **PHP داخل Image:** ندارد (`mod_php` و باینری `php` موجود نیستند)
- **Stop Signal:** `SIGWINCH` (سیگنال استاندارد Graceful Shutdown در Apache)
- **تست داخلی Build:** اجرای `httpd -t` هنگام Build
- **Healthcheck:** `wget -qO- http://127.0.0.1/healthz`
- **Labelها:** `com.dockerlab.managed=true`، `com.dockerlab.component=apache`، `com.dockerlab.version=stable`، `com.dockerlab.apache.version=2.4.72`، `com.dockerlab.schema.version=1`، `com.dockerlab.manifest.hash=<sha256>`
