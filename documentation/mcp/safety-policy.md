# سیاست ایمنی MCP در DockerLab

1. **Read-only First:** تمام بازرسی‌های Docker باید ابتدا از طریق `dockerlab-docker-ro` انجام شوند.
2. **No Silent Mutation:** هیچ عملیات تغییردهنده یا مخرب بدون توضیح اثر، شناسایی منابع مرتبط و تأیید مشخص کاربر انجام نمی‌شود.
3. **No Secret Exposure:** هیچ Password، API Key یا Tokenی در فایل‌های کانفیگ MCP یا ریپازیتوری ذخیره نمی‌شود.
4. **No Untrusted Docker Socket Mounts:** `/var/run/docker.sock` در اختیار Containerهای ناشناس قرار نمی‌گیرد.
5. **Explicit Confirmation Scope:** تأیید یک عملیات فقط برای همان عملیات و همان منبع معتبر است.
