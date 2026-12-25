# عیب‌یابی WSL2 و Docker Desktop

- **هشدار `localhost proxy configuration` در WSL:** در حالت NAT این هشدار طبیعی است؛ برای بررسی دسترسی اینترنت Docker از داخل Container تست کنید:
  ```bash
  docker run --rm --entrypoint curl dockerlab/php:8.5-base -sI --max-time 8 https://pecl.php.net/
  ```
- **فراخوانی `wsl` با کوتیشن و متغیرهای `$` از PowerShell:** ممکن است `$var` در عبور بین PowerShell و `wsl` حذف یا تغییر کند؛ برای دستورات پیچیده از فایل اسکریپت `.sh` داخل WSL استفاده کنید.
- **PowerShell 5.1 و UTF-8 BOM:** هنگام Pipe کردن JSON از PowerShell به stdin اسکریپت‌ها، BOM ممکن است اضافه شود؛ سرور `dockerlab_readonly_mcp.py` به‌طور پیش‌فرض BOM را پاک می‌کند.
