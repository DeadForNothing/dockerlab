# Apache Dockerfile & Manifest Review

[English](#english) | [فارسی](#فارسی)

---

# English

> **v2.0.0 image model:** `v2.0.0` templates mount base configs read-only (`:ro`) directly onto official pinned `httpd:*-alpine` images (no custom Apache rebuild required). The Dockerfile and legacy `dockerlab/apache:stable` image remain supported for older projects and standalone builds.

- **Pinned Base Image (no `latest`):** `httpd:2.4.72-alpine` (`sha256:5f1037c652aeef1cba075073b478cccb3427c3926acf939f838f3eba33425b34`)
- **Legacy Output Tag:** `dockerlab/apache:stable`
- **PHP Inside Image:** None (neither `mod_php` nor the `php` binary is present)
- **Stop Signal:** `SIGWINCH` (standard Apache graceful shutdown signal)
- **Build-Time Check:** Runs `httpd -t` during build
- **Healthcheck:** `wget -qO- http://127.0.0.1/healthz`
- **Labels:** `com.dockerlab.managed=true`, `com.dockerlab.component=apache`, `com.dockerlab.version=stable`, `com.dockerlab.apache.version=2.4.72`, `com.dockerlab.schema.version=1`, `com.dockerlab.manifest.hash=<sha256>`

---

<div dir="rtl" align="right">

# فارسی

> **مدل Image در `v2.0.0`:** قالب‌های `v2.0.0` تنظیمات پایه را به‌صورت read-only (`:ro`) مستقیماً روی Image رسمی و پین‌شده `httpd:*-alpine` مانت می‌کنند. Dockerfile و Image قدیمی `dockerlab/apache:stable` همچنان برای پروژه‌های قدیمی‌تر و اجرای مستقل پشتیبانی می‌شوند.

- **Base Image پین‌شده (بدون `latest`):** `httpd:2.4.72-alpine` (`sha256:5f1037c652aeef1cba075073b478cccb3427c3926acf939f838f3eba33425b34`)
- **Tag خروجی (legacy):** `dockerlab/apache:stable`
- **PHP داخل Image:** ندارد (`mod_php` و باینری `php` موجود نیستند)
- **Stop Signal:** `SIGWINCH` (سیگنال استاندارد Graceful Shutdown در Apache)
- **تست داخلی Build:** اجرای `httpd -t` هنگام Build
- **Healthcheck:** `wget -qO- http://127.0.0.1/healthz`
- **Labelها:** `com.dockerlab.managed=true`، `com.dockerlab.component=apache`، `com.dockerlab.version=stable`، `com.dockerlab.apache.version=2.4.72`، `com.dockerlab.schema.version=1`، `com.dockerlab.manifest.hash=<sha256>`

</div>
