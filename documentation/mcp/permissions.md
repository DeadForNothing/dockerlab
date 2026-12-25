# MCP Permissions and Technical Boundaries

[English](#english) | [فارسی](#فارسی)

---

# English

## `dockerlab-docker-ro` Tools (Hard Technical Enforcement)

This server exposes only the tools below. There are **no** delete, stop, build, or `exec` tools:

| Tool | Type | Technical Constraint |
| --- | --- | --- |
| `docker_list_containers` | Read-only | `docker ps` only |
| `docker_list_images` | Read-only | Regex validation for filter and repository |
| `docker_list_volumes` | Read-only | `ls`/`inspect` only |
| `docker_list_networks` | Read-only | `ls` only |
| `docker_inspect` | Read-only | Blocks flag injection with regex |
| `docker_container_logs` | Read-only | `tail` capped between `1` and `500` lines |
| `docker_stats` | Read-only | `--no-stream` only |
| `docker_compose_status` | Read-only | `docker compose ls --all` only |
| `docker_system_df` | Read-only | Disk usage report only |

## Known Technical Constraints in Docker MCP Toolkit

1. The experimental `dynamic-tools` feature is globally **enabled** in the current Docker MCP Toolkit installation, adding internal management tools (`mcp-find`, `mcp-add`, `mcp-remove`, `code-mode`, `mcp-exec`, `mcp-config-set`). To make the gateway stricter, disable it with:
   ```powershell
   docker mcp feature disable dynamic-tools
   ```
2. During dry-run testing, `docker-docs` logged a local OAuth stream warning (`dockerBackendApiServer`) but listed `1 tool` and reached `Initialized` with no errors.
3. The technical restriction on `dockerlab-docker-ro` is hard (destructive tools do not exist), but when Antigravity runs terminal commands directly, following [DOCKER_SAFETY.md](../../DOCKER_SAFETY.md) and [AGENTS.md](../../AGENTS.md) remains mandatory.

---

<div dir="rtl" align="right">

# فارسی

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

</div>
