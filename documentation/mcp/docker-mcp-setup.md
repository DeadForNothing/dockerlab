# راه‌اندازی Docker MCP در DockerLab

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
