# Apache & Nginx Coexistence in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

Apache and Nginx are designed as completely independent components and can run **simultaneously** without port conflicts:

| Service | Default Image (`v2.0.0` templates) | Legacy Image | Default HTTP Port | Default HTTPS Port | Shared Network |
| --- | --- | --- | --- | --- | --- |
| **Nginx** | `nginx:1.30.9-alpine` (read-only config mounts) | `dockerlab/nginx:stable` | `127.0.0.1:8088` | `127.0.0.1:8443` | `dockerlab-proxy` |
| **Apache** | `httpd:2.4.72-alpine` (read-only config mounts) | `dockerlab/apache:stable` | `127.0.0.1:8082` | `127.0.0.1:8444` | `dockerlab-proxy` |

*(Ports `80` and `8080` are occupied by another service in WSL and are left untouched.)*

Each project chooses whether to run behind **Nginx** or **Apache**, and both connect to the same `dockerlab/php:*` images.

---

<div dir="rtl" align="right">

# فارسی

Apache و Nginx به‌عنوان دو جزء کاملاً مستقل طراحی شده‌اند و می‌توانند **به‌صورت هم‌زمان** بدون هیچ تداخلی اجرا شوند:

| سرویس | Image پیش‌فرض (قالب‌های `v2.0.0`) | Image قدیمی (legacy) | پورت پیش‌فرض HTTP | پورت پیش‌فرض HTTPS | شبکه مشترک |
| --- | --- | --- | --- | --- | --- |
| **Nginx** | `nginx:1.30.9-alpine` (مانت read-only کانفیگ) | `dockerlab/nginx:stable` | `127.0.0.1:8088` | `127.0.0.1:8443` | `dockerlab-proxy` |
| **Apache** | `httpd:2.4.72-alpine` (مانت read-only کانفیگ) | `dockerlab/apache:stable` | `127.0.0.1:8082` | `127.0.0.1:8444` | `dockerlab-proxy` |

*(پورت‌های `80` و `8080` در WSL توسط سرویس دیگری اشغال هستند و دست‌کاری نشده‌اند.)*

هر پروژه می‌تواند با تنظیمات خود تعیین کند پشت **Nginx** قرار بگیرد یا پشت **Apache** — و هر دو به همان Imageهای `dockerlab/php:*` متصل می‌شوند.

</div>
