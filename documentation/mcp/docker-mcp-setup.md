# Docker MCP Setup in DockerLab

[English](#english) | [فارسی](#فارسی)

---

# English

## Verified Environment Status

- **Docker Engine / Desktop:** `29.10.2`
- **Docker Compose:** `v5.8.1`
- **Docker MCP Toolkit CLI:** `v0.44.3` (on Windows and WSL)
- **Official Catalog:** `mcp/docker-mcp-catalog:latest` (`310` servers)
- **Key finding:** The official `mcp/docker-mcp-catalog:latest` catalog includes `docker-docs` (official docs search) and `dockerhub`, **but no official read-only server for directly inspecting Docker Engine, containers, volumes, or Compose**.

## Dual Safe Architecture

1. **`docker-mcp-toolkit` (official Docker MCP Toolkit):**
   - Dedicated `dockerlab` profile created with:
     ```powershell
     docker mcp profile create --name dockerlab --id dockerlab --server catalog://mcp/docker-mcp-catalog/docker-docs
     ```
   - Enables only `docker-docs` (read-only Docker documentation).
2. **`dockerlab-docker-ro` (local read-only inspector):**
   - File: `infrastructure/mcp/dockerlab_readonly_mcp.py`
   - Uses Python stdlib only (no `npm`, no `pip`, no mounting `/var/run/docker.sock` inside a third-party container).
   - **Technically exposes only 9 read-only tools** with no mutating or destructive tools implemented.

---

<div dir="rtl" align="right">

# فارسی

## وضعیت واقعی محیط (بررسی‌شده)

- **Docker Engine / Desktop:** `29.10.2`
- **Docker Compose:** `v5.8.1`
- **Docker MCP Toolkit CLI:** `v0.44.3` (روی Windows و WSL)
- **Catalog رسمی:** `mcp/docker-mcp-catalog:latest` (دارای `310` سرور)
- **یافته مهم:** در کاتالوگ رسمی `mcp/docker-mcp-catalog:latest` سرورهای `docker-docs` (جستجوی مستندات رسمی) و `dockerhub` موجود هستند، **اما هیچ سرور رسمی Read-only برای بازرسی مستقیم Docker Engine/Containers/Volumes/Compose وجود ندارد.**

## معماری دوگانه و امن DockerLab

1. **`docker-mcp-toolkit` (رسمی Docker MCP Toolkit):**
   - پروفایل اختصاصی `dockerlab` با دستور زیر ساخته شده است:
     ```powershell
     docker mcp profile create --name dockerlab --id dockerlab --server catalog://mcp/docker-mcp-catalog/docker-docs
     ```
   - فقط سرور `docker-docs` (مستندات فقط-خواندنی Docker) در آن فعال است.
2. **`dockerlab-docker-ro` (بازرس محلی Read-only):**
   - فایل: `infrastructure/mcp/dockerlab_readonly_mcp.py`
   - فقط از stdlib پایتون استفاده می‌کند (بدون `npm`، بدون `pip`، بدون Mount کردن `/var/run/docker.sock` داخل Container شخص ثالث).
   - **به‌صورت فنی فقط ۹ ابزار Read-only دارد** و هیچ ابزار تغییردهنده یا مخربی داخل آن پیاده‌سازی نشده است.

</div>
