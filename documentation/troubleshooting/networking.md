# Troubleshooting Networking Issues

[English](#english) | [فارسی](#فارسی)

---

# English

- **Port conflict:** Check which process occupies the port with `ss -tulpn | grep :<port>` in WSL or `netstat -ano | findstr :<port>` in Windows.
- **Services cannot reach each other:** Ensure both services share a Compose network and connect using the service name (for example `db`) instead of `localhost`.
- **Cannot access from Windows browser:** Ensure the port is mapped as `127.0.0.1:<host>:<container>`.

---

<div dir="rtl" align="right">

# فارسی

- **Port conflict:** با `ss -tulpn | grep :<port>` در WSL یا `netstat -ano | findstr :<port>` در Windows بررسی کنید چه پردازشی پورت را گرفته است.
- **عدم اتصال سرویس‌ها به هم:** مطمئن شوید هر دو سرویس روی یک Network مشترک در Compose هستند و از نام سرویس (مثلاً `db`) استفاده می‌کنید نه `localhost`.
- **مشکل دسترسی از مرورگر ویندوز:** مطمئن شوید پورت روی `127.0.0.1:<host>:<container>` مپ شده است.

</div>
