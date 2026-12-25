# سطوح دسترسی و محدودیت‌های فنی MCP

## ابزارهای `dockerlab-docker-ro` (محدودسازی فنی واقعی)

این سرور فقط ابزارهای زیر را ارائه می‌دهد و **هیچ** ابزار حذف، توقف، ساخت یا `exec` وجود ندارد:

| ابزار | نوع | محدودیت فنی |
| --- | --- | --- |
| `docker_list_containers` | Read-only | فقط `docker ps` |
| `docker_list_images` | Read-only | اعتبارسنجی Filter و Repository با Regex |
| `docker_list_volumes` | Read-only | فقط `ls`/`inspect` |
| `docker_list_networks` | Read-only | فقط `ls` |
| `docker_inspect` | Read-only | مسدودسازی flag injection با Regex |
| `docker_container_logs` | Read-only | محدود به `tail` بین `1` تا `500` خط |
| `docker_stats` | Read-only | فقط `--no-stream` |
| `docker_compose_status` | Read-only | فقط `docker compose ls --all` |
| `docker_system_df` | Read-only | فقط گزارش مصرف فضا |

## محدودیت‌های فنی شفاف در Docker MCP Toolkit

1. ویژگی آزمایشی `dynamic-tools` در نصب فعلی Docker MCP Toolkit به‌صورت سراسری **فعال** است که ابزارهای مدیریتی داخلی (`mcp-find`، `mcp-add`، `mcp-remove`، `code-mode`، `mcp-exec`، `mcp-config-set`) را اضافه می‌کند. اگر می‌خواهید Gateway سخت‌گیرانه‌تر شود، می‌توانید با دستور زیر آن را خاموش کنید:
   ```powershell
   docker mcp feature disable dynamic-tools
   ```
2. در تست dry-run، `docker-docs` روی هشدار OAuth stream محلی (`dockerBackendApiServer`) لاگ داد اما بدون خطا `1 tool` را فهرست کرد و `Initialized` شد.
3. محدودسازی فنی `dockerlab-docker-ro` قطعی است (ابزار مخرب اصلاً وجود ندارد)، اما اگر Antigravity مستقیماً از ترمینال استفاده کند، رعایت قوانین [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) و [AGENTS.md](../../AGENTS.md) ضروری است.
