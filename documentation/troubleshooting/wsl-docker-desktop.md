# Troubleshooting WSL2 and Docker Desktop

[English](#english) | [فارسی](#فارسی)

---

# English

- **`localhost proxy configuration` warning in WSL:** Normal in NAT mode; verify outbound internet access from inside a container with:
  ```bash
  docker run --rm --entrypoint curl dockerlab/php:8.5-base -sI --max-time 8 https://pecl.php.net/
  ```
- **Calling `wsl` with quotes and `$` variables from PowerShell:** `$var` may be stripped or expanded between PowerShell and `wsl`; put complex commands inside a `.sh` script file within WSL.
- **PowerShell 5.1 and UTF-8 BOM:** Piping JSON from PowerShell into script `stdin` may prepend a BOM; `dockerlab_readonly_mcp.py` strips BOM automatically by default.

---

<div dir="rtl" align="right">

# فارسی

- **هشدار `localhost proxy configuration` در WSL:** در حالت NAT این هشدار طبیعی است؛ برای بررسی دسترسی اینترنت Docker از داخل Container تست کنید:
  ```bash
  docker run --rm --entrypoint curl dockerlab/php:8.5-base -sI --max-time 8 https://pecl.php.net/
  ```
- **فراخوانی `wsl` با کوتیشن و متغیرهای `$` از PowerShell:** ممکن است `$var` در عبور بین PowerShell و `wsl` حذف یا تغییر کند؛ برای دستورات پیچیده از فایل اسکریپت `.sh` داخل WSL استفاده کنید.
- **PowerShell 5.1 و UTF-8 BOM:** هنگام Pipe کردن JSON از PowerShell به stdin اسکریپت‌ها، BOM ممکن است اضافه شود؛ سرور `dockerlab_readonly_mcp.py` به‌طور پیش‌فرض BOM را پاک می‌کند.

</div>
