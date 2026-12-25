# Integrating Docker MCP with Antigravity

[English](#english) | [فارسی](#فارسی)

---

# English

Antigravity's global MCP configuration file is located at:

```text
%USERPROFILE%\.gemini\config\mcp_config.json
```

DockerLab entries (leaving existing `laravel-boost` and `rea` settings untouched; replace `<user>` with your WSL username):

```json
{
  "dockerlab-docker-ro": {
    "command": "python",
    "args": [
      "\\\\wsl.localhost\\Ubuntu-24.04\\home\\<user>\\DockerLab\\infrastructure\\mcp\\dockerlab_readonly_mcp.py"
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

## Activation and Verification

1. After updating `mcp_config.json`, reload or restart Antigravity once so both servers appear in the MCP list.
2. Verify the Toolkit profile:
   ```powershell
   docker mcp profile show dockerlab
   docker mcp gateway run --profile dockerlab --dry-run
   ```
3. No credentials or tokens are stored inside `mcp_config.json`.

---

<div dir="rtl" align="right">

# فارسی

پیکربندی سراسری MCP در Antigravity در فایل زیر قرار دارد:

```text
%USERPROFILE%\.gemini\config\mcp_config.json
```

بخش مربوط به DockerLab (بدون دست‌کاری تنظیمات قبلی `laravel-boost` و `rea`؛ مقدار `<user>` را با نام کاربری WSL خود جایگزین کنید):

```json
{
  "dockerlab-docker-ro": {
    "command": "python",
    "args": [
      "\\\\wsl.localhost\\Ubuntu-24.04\\home\\<user>\\DockerLab\\infrastructure\\mcp\\dockerlab_readonly_mcp.py"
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

</div>
