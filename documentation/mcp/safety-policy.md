# MCP Safety Policy in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

1. **Read-only First:** All Docker inspections should start through `dockerlab-docker-ro`.
2. **No Silent Mutation:** No mutating or destructive operation may run without explaining the impact, identifying affected resources, and obtaining explicit user confirmation.
3. **No Secret Exposure:** No passwords, API keys, or tokens may be stored in MCP configuration files or the repository.
4. **No Untrusted Docker Socket Mounts:** Never mount `/var/run/docker.sock` into unknown or untrusted containers.
5. **Explicit Confirmation Scope:** Approval for an operation applies strictly to that specific operation and resource.

---

<div dir="rtl" align="right">

# فارسی

1. **Read-only First:** تمام بازرسی‌های Docker باید ابتدا از طریق `dockerlab-docker-ro` انجام شوند.
2. **No Silent Mutation:** هیچ عملیات تغییردهنده یا مخرب بدون توضیح اثر، شناسایی منابع مرتبط و تأیید مشخص کاربر انجام نمی‌شود.
3. **No Secret Exposure:** هیچ Password، API Key یا Tokenی در فایل‌های کانفیگ MCP یا ریپازیتوری ذخیره نمی‌شود.
4. **No Untrusted Docker Socket Mounts:** `/var/run/docker.sock` در اختیار Containerهای ناشناس قرار نمی‌گیرد.
5. **Explicit Confirmation Scope:** تأیید یک عملیات فقط برای همان عملیات و همان منبع معتبر است.

</div>
