# اتصال Docker MCP به Antigravity

پیکربندی سراسری MCP در Antigravity در فایل زیر قرار دارد:

```text
C:\Users\AliReza\.gemini\config\mcp_config.json
```

بخش مربوط به DockerLab (بدون دست‌کاری تنظیمات قبلی `laravel-boost` و `rea`):

```json
{
  "dockerlab-docker-ro": {
    "command": "python",
    "args": [
      "\\\\wsl.localhost\\Ubuntu-24.04\\home\\alireza\\DockerLab\\infrastructure\\mcp\\dockerlab_readonly_mcp.py"
    ]
  },
  "docker-mcp-toolkit": {
    "command": "docker",
    "args": [
      "mcp",
      "gateway",
      "run",
      "--profile",
      "dockerlab"
    ]
  }
}
```

## نکات فعال‌سازی و بررسی

1. پس از تغییر `mcp_config.json`، Antigravity را یک‌بار Reload/Restart کنید تا دو سرور جدید در لیست MCP بارگذاری شوند.
2. برای بررسی پروفایل Toolkit:
   ```powershell
   docker mcp profile show dockerlab
   docker mcp gateway run --profile dockerlab --dry-run
   ```
3. هیچ Credential یا Tokenی داخل `mcp_config.json` قرار نگرفته است.
