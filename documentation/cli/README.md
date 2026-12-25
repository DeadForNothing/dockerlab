# DockerLab `dev` CLI Reference (`v2.0.0`)

[English](#english) | [فارسی](#فارسی)

---

# English

`dev` (`cli/dev`, symlinked at `~/.local/bin/dev`) is a modular, **stack-agnostic** CLI for managing project lifecycles in DockerLab. All 6 stacks (`wordpress`, `laravel`, `python`, `node`, `go`, `rust`) are discovered dynamically from `templates/<stack>/adapter.json` with zero hardcoded stack branches in `cli/core/`.

## 1. Command Reference (`v2.0.0`)

```bash
# Help, version, guides & fast zero-Docker tab completion
dev -h / dev --help
dev -V / dev --version                               # dev 2.0.0
dev --no-color --help
dev help [command] [subcommand]
dev guide --list
dev guide [topic] [--pager]                          # quickstart, stacks, db, snapshots, services, profiles, upgrades, lifecycle, php, safety, or stack name
dev completion bash > ~/.local/share/bash-completion/completions/dev
dev completion zsh

# Official tag lookup (24h local cache), webserver switching & guarded upgrades with rollback
dev images tags <service> [--refresh] [--limit N] [--json]
dev web switch <name> <nginx|apache> [--tag <tag>]
dev upgrade <name> web --tag <tag>
dev upgrade <name> php --version <8.x> [--force]

# Shared infrastructure (NEVER passes -v)
dev infra up [--tools] [--postgres]
dev infra status
dev infra down

# Create projects (shared DB or isolated local-db via --db-version)
dev stacks
dev create <stack> <name> [--port <p>] [--extra-port name=port] [--dir <path>] \
           [--runtime-version <v>] [--app-version <ver>] [--web <type>] [--web-tag <tag>] \
           [--db mariadb|postgres|none] [--db-version <tag>] [--mode fresh|empty] \
           [--tools] [--no-start] [--dry-run]
dev register <path>

# Daily lifecycle
dev list [--state running|stopped|archived|configured] [--stack <st>]
dev status [name]
dev start <name> [--tools]
dev stop <name>
dev restart <name>
dev sync <name>

# Online DB snapshots (MariaDB & PostgreSQL, shared & local-db, mode 0600 + SHA-256)
dev snapshot create <name> [--label <slug>]
dev snapshot list <name>
dev snapshot restore <name> <id-or-path> --confirm <name>
dev snapshot delete <name> <id-or-path> --confirm <name>

# Optional mid-project services
dev service list <name>
dev service add redis <name>
dev service remove redis <name> [--force]

# Archiving, restoring & explicit deletion
dev archive <name> [--dump-db]                       # keeps source, dockerlab.yml & volumes; records db_mode
dev restore <name> [--restore-db <file>] [--no-start]
dev delete <name> --runtime-only --confirm <name>
dev delete <name> --purge-all --confirm <name>

# Logs, exec, hooks, PHP inspection & safe cleanup (with archived-project image refcount)
dev logs <name> [service] [--tail 50]
dev exec <name> <service> -- <cmd...>
dev run <name> <hook>
dev php list
dev php check <name>
dev php enable <ext> <name>
dev php disable <ext> <name>
dev clean --dry-run                                  # alias for `dev cleanup`
dev clean --execute [--containers] [--networks] [--dangling-images] [--unused-images]
```

## 2. Adding a New Stack Adapter

Add `templates/<stack>/` with `adapter.json`, `compose.yml`, `dockerlab.yml`, `.env.example`, `.gitignore`, optional `adapter.sh` (`chmod +x`), optional pure-English `guide.md` (no HTML tags), and bilingual `README.md`. No changes to `cli/` are required.

---

<div dir="rtl" align="right">

# فارسی

ابزار **`dev`** (`cli/dev`، لینک‌شده در `~/.local/bin/dev`) یک CLI ماژولار و **مستقل از استک** برای مدیریت چرخه حیات پروژه‌ها در DockerLab (`v2.0.0`) است. تمام ۶ استک (`wordpress`، `laravel`، `python`، `node`، `go`، `rust`) به‌صورت پویا از `templates/<stack>/adapter.json` کشف می‌شوند.

## ۱. خلاصه قابلیت‌های کلیدی (`v2.0.0`)

- **راهنما و تکمیل خودکار سریع:** `dev --help`، `dev help [cmd]`، `dev guide [topic]` و `dev completion {bash,zsh}` (مبتنی بر `dev __complete` بدون فراخوانی `docker`).
- **تگ‌های رسمی، سوییچ وب‌سرور و ارتقای کنترل‌شده:** `dev images tags <svc>` (کش ۲۴ ساعته)، `dev web switch <name> <nginx|apache>`، `dev upgrade <name> web --tag <tag>` و `dev upgrade <name> php --version <8.x> [--force]` (همراه گارد `composer.json` و Rollback خودکار).
- **دیتابیس مشترک یا `local-db` ایزوله:** انتخاب `--db mariadb|postgres|none` و `--db-version <tag>` (مدیریت خودکار مسیر مانت PostgreSQL `<=17` و `>=18`).
- **Snapshot آنلاین و Redis اختیاری:** `dev snapshot {create,list,restore,delete}` (`0600` + SHA-256، سازگار با `shared` و `local`) و `dev service {list,add,remove} redis`.
- **بایگانی، بازیابی و پاک‌سازی امن:** `dev archive --dump-db` (حفظ سورس و Volumeها)، `dev restore --restore-db`، `dev delete --confirm <name>` و `dev clean --dry-run` / `--execute --unused-images` (با شمارش ارجاع ایمیج در پروژه‌های `archived` و گارد `fail-safe`).
- **مدیریت PHP:** `dev php {list,check,enable,disable}`.

## ۲. راهنمای افزودن آداپتر جدید

کافی است یک پوشه در `templates/<stack>/` همراه `adapter.json`، `compose.yml`، `dockerlab.yml`، `.env.example`، `.gitignore`، `adapter.sh` اختیاری (`chmod +x`)، `guide.md` اختیاری (فقط انگلیسی و بدون HTML برای ترمینال) و `README.md` دوزبانه اضافه کنید — بدون هیچ تغییری در هسته `cli/`.

> **نکته فعال‌سازی Bash Completion (بدون `sudo`):** در Ubuntu 24.04 دستور `dev completion bash > ~/.local/share/bash-completion/completions/dev` به‌صورت خودکار در شل‌های جدید بارگذاری می‌شود.

</div>
