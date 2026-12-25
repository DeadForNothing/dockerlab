"""Structured CLI metadata, grouped help docs, and dynamic topic/stack guides (zero hardcoded stacks)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, TextIO

from .adapters import discover_adapters
from .config import DOCKERLAB_ROOT, REGISTRY_PATH

CLI_VERSION = "2.2.0"

# ANSI SGR codes (emitted ONLY when stdout is a TTY and NO_COLOR / --no-color are not set)
_RESET = "\033[0m"
_BOLD = "\033[1m"
_CYAN = "\033[36m"
_DIM = "\033[2m"


def use_color(no_color: bool = False, stream: TextIO | None = None) -> bool:
    if no_color or os.environ.get("NO_COLOR"):
        return False
    target = stream if stream is not None else sys.stdout
    try:
        return bool(target.isatty())
    except Exception:
        return False


def _fmt(text: str, code: str, color: bool) -> str:
    return f"{code}{text}{_RESET}" if color else text


def format_version() -> str:
    return (
        f"dev {CLI_VERSION}\n"
        f"DockerLab root: {DOCKERLAB_ROOT}\n"
        f"Registry:       {REGISTRY_PATH}"
    )


# Single structured source of truth for help output AND future `dev completion`.
ROOT_COMMAND_GROUPS: list[tuple[str, list[tuple[str, str]]]] = [
    ("PROJECT LIFECYCLE", [
        ("create",   "Create a new project from a stack adapter"),
        ("adopt",    "Adopt an existing local or Git project without polluting .git"),
        ("register", "Non-destructively register an existing project directory"),
        ("start",    "Sync env, start project containers, and run healthcheck"),
        ("stop",     "Stop project containers (preserves containers and volumes)"),
        ("restart",  "Sync env and recreate/restart project containers"),
        ("archive",  "Archive project runtime (keeps source, config, and volumes)"),
        ("restore",  "Restore an archived project (optional explicit DB import)"),
        ("delete",   "Delete runtime or entire project (requires --confirm <name>)"),
        ("sync",     "Sync .env from dockerlab.yml while preserving existing secrets"),
        ("snapshot", "Create, list, restore, or delete online database snapshots"),
        ("service",  "Inspect, add, or remove optional project services (e.g., redis)"),
    ]),
    ("INSPECTION & DAILY WORK", [
        ("list",     "List registered projects across all stacks"),
        ("status",   "Show detailed JSON status for a project (or list all)"),
        ("logs",     "View container logs for a project or specific service"),
        ("exec",     "Execute a command inside a running project container"),
        ("run",      "Run an adapter-defined hook for a project"),
    ]),
    ("STACKS, RUNTIME & INFRASTRUCTURE", [
        ("stacks",   "List available stack adapters discovered from templates/"),
        ("infra",    "Manage shared infrastructure (MariaDB, Redis, phpMyAdmin, PostgreSQL)"),
        ("images",   "Browse cached official Docker Hub tags (image-policy allowlist)"),
        ("web",      "Switch project webserver (nginx <-> apache) with config test gate"),
        ("upgrade",  "Upgrade project components safely with rollback (web, php)"),
        ("php",      "Inspect shared dockerlab/php images and manage project extensions"),
    ]),
    ("MAINTENANCE & HELP", [
        ("cleanup",    "Safe cleanup of ephemeral DockerLab resources (alias: clean)"),
        ("help",       "Display help for a command or subcommand"),
        ("guide",      "Show topic guides and dynamic per-stack guides"),
        ("completion", "Generate shell tab-completion scripts (bash, zsh)"),
    ]),
]

COMMAND_SPECS: dict[str, dict[str, Any]] = {
    "create": {
        "summary": "Create a new project from a stack adapter",
        "description": (
            "Copies a stack template from templates/<stack>/, validates runtime/webserver/database "
            "choices against adapter.json, allocates free localhost ports, initializes shared cache "
            "volume ownership when declared, provisions an isolated database (unless --db none), "
            "writes mode-0600 .env secrets, runs post_create, registers the project, and starts it."
        ),
        "examples": [
            "dev create wordpress my-site --web nginx --web-tag 1.30.9-alpine --runtime-version 8.4",
            "dev create wordpress my-site --db mariadb --db-version 10.11.20 --mode fresh",
            "dev create go my-api --db postgres --db-version 17.12-alpine --mode fresh",
            "dev create wordpress my-site --app-version 6.7.2 --no-start",
            "dev create laravel my-app --db postgres --extra-port vite=5174",
            "dev create node my-web --db none --dry-run",
        ],
        "see_also": ["dev adopt", "dev stacks", "dev guide quickstart", "dev guide db", "dev guide stacks"],
    },
    "adopt": {
        "summary": "Adopt an existing local or Git project without polluting .git",
        "description": (
            "Detects stack dynamically from templates/*/adapter.json (`detect`), runs the adapter's "
            "read-only `inspect` hook (zero secrets printed), checks PHP composer.json compatibility, "
            "accepts an optional allowlisted YAML spec (`--spec` or embedded dockerlab.yml/.dockerlab.yml), "
            "backs up <source>/.env (mode 0600) before first sync, supports optional `--import-db` "
            "(.sql/.sql.gz) and `--install-deps`. Local directories attach in-place via SOURCE_DIR by default."
        ),
        "examples": [
            "dev adopt ./my-laravel-app --dry-run",
            "dev adopt ./my-laravel-app --profile vite --import-db dump.sql.gz --yes",
            "dev adopt https://github.com/org/repo.git --branch main --yes",
            "dev adopt ./my-wp-site --copy --yes",
            "dev adopt ./my-app --spec adopt-spec.yml --dry-run",
        ],
        "see_also": ["dev guide adopt", "dev create", "dev register", "dev stacks"],
    },
    "register": {
        "summary": "Non-destructively register an existing project directory",
        "description": (
            "Reads dockerlab.yml (and optional .env ports) from an existing project directory and "
            "adds it to ~/.dockerlab/projects.json without modifying files or containers."
        ),
        "examples": [
            "dev register ~/Projects/wordpress/my-site",
            "dev register .",
        ],
        "see_also": ["dev adopt", "dev list", "dev status", "dev sync"],
    },
    "start": {
        "summary": "Sync env, start project containers, and run healthcheck",
        "description": (
            "Starts ONLY required shared infrastructure services (never recreates already-healthy "
            "unrelated services), aligns adapter-declared shared cache volumes, syncs .env, starts "
            "Compose services for active profiles, checks declared runtime extensions, and probes "
            "the project's localhost healthcheck without going through HTTP proxies."
        ),
        "examples": [
            "dev start my-app",
            "dev start my-site --tools",
        ],
        "see_also": ["dev stop", "dev restart", "dev status", "dev logs"],
    },
    "stop": {
        "summary": "Stop project containers (preserves containers and volumes)",
        "description": (
            "Stops containers across all Compose profiles defined for the project while keeping "
            "stopped containers and all persistent volumes intact for fast daily restarts."
        ),
        "examples": [
            "dev stop my-app",
        ],
        "see_also": ["dev adopt", "dev stop", "dev archive", "dev guide lifecycle"],
    },
    "restart": {
        "summary": "Sync env and recreate/restart project containers",
        "description": (
            "Re-syncs .env from dockerlab.yml, cleanly tears down containers belonging to disabled "
            "profiles (without -v), and recreates containers for the newly active profiles."
        ),
        "examples": [
            "dev restart my-app",
        ],
        "see_also": ["dev sync", "dev guide profiles", "dev logs"],
    },
    "archive": {
        "summary": "Archive project runtime (keeps source, config, and volumes)",
        "description": (
            "Optionally dumps the project's database to .dockerlab/archives/*.sql.gz (mode 0600), "
            "removes temporary containers across all profiles and the empty dlab-edge-<name> network, "
            "verifies teardown completed (0 containers, network removed), and writes archive-meta.json "
            "including db_engine. Source code, dockerlab.yml, and volumes are preserved."
        ),
        "examples": [
            "dev archive my-app --dump-db",
            "dev archive my-static-site",
        ],
        "see_also": ["dev adopt", "dev restore", "dev delete", "dev guide lifecycle"],
    },
    "restore": {
        "summary": "Restore an archived project (optional explicit DB import)",
        "description": (
            "Re-checks port availability, optionally imports an explicit *.sql.gz dump (verifying "
            "db_engine matches archive-meta.json if present), and recreates project containers from "
            "shared images. Database import is never automatic."
        ),
        "examples": [
            "dev restore my-app",
            "dev restore my-app --restore-db .dockerlab/archives/my-app-20261225T120000+0000.sql.gz",
            "dev restore my-app --no-start",
        ],
        "see_also": ["dev adopt", "dev archive", "dev status", "dev guide lifecycle"],
    },
    "delete": {
        "summary": "Delete runtime or entire project (requires --confirm <name>)",
        "description": (
            "Explicitly removes either only the temporary runtime (--runtime-only) or the runtime, "
            "project directory, and registry entry (--purge-all). Always requires --confirm <name>. "
            "Shared database volumes and databases are never deleted automatically."
        ),
        "examples": [
            "dev delete my-app --runtime-only --confirm my-app",
            "dev delete my-app --purge-all --confirm my-app",
        ],
        "see_also": ["dev archive", "dev guide safety"],
    },
    "sync": {
        "summary": "Sync .env from dockerlab.yml while preserving existing secrets",
        "description": (
            "Regenerates project root .env (mode 0600) from dockerlab.yml and infrastructure/.env, "
            "preserving existing DB passwords and app secrets, then executes the adapter's sync_env "
            "hook (if defined) to keep src/.env aligned."
        ),
        "examples": [
            "dev sync my-app",
        ],
        "see_also": ["dev adopt", "dev restart", "dev guide profiles", "dev guide db"],
    },
    "snapshot": {
        "summary": "Create, list, restore, or delete online database snapshots",
        "description": (
            "Manages mode-0600 compressed SQL snapshots stored in <project>/.dockerlab/snapshots/ "
            "with SHA-256 checksums and optional src/.git metadata. Works online without stopping "
            "containers across both MariaDB and PostgreSQL."
        ),
        "examples": [
            "dev snapshot create my-site --label before-upgrade",
            "dev snapshot list my-site",
            "dev snapshot restore my-site 20261225T120000Z-before-upgrade --confirm my-site",
            "dev snapshot delete my-site 20261225T120000Z-before-upgrade --confirm my-site",
        ],
        "see_also": ["dev guide snapshots", "dev adopt", "dev archive", "dev restore"],
    },
    "snapshot create": {
        "summary": "Create an online database snapshot without stopping containers",
        "description": "Dumps MariaDB or PostgreSQL to .dockerlab/snapshots/<timestamp>[-<label>].sql.gz (0600) plus .meta.json.",
        "examples": [
            "dev snapshot create my-site",
            "dev snapshot create my-site --label pre-migration",
        ],
        "see_also": ["dev snapshot list", "dev snapshot restore", "dev guide snapshots"],
    },
    "snapshot list": {
        "summary": "List database snapshots for a project (newest first)",
        "description": "Displays ID, timestamp, label, DB engine, size, Git branch/commit, and short SHA-256.",
        "examples": [
            "dev snapshot list my-site",
        ],
        "see_also": ["dev snapshot create", "dev snapshot restore"],
    },
    "snapshot restore": {
        "summary": "Restore a database snapshot (verifies db_engine & SHA-256)",
        "description": "Requires --confirm <name>, rejects paths outside .dockerlab/snapshots/, and verifies checksum before importing.",
        "examples": [
            "dev snapshot restore my-site 20261225T120000Z-pre-migration --confirm my-site",
        ],
        "see_also": ["dev snapshot list", "dev guide snapshots"],
    },
    "snapshot delete": {
        "summary": "Delete a snapshot (.sql.gz + .meta.json pair)",
        "description": "Requires --confirm <name> and restricts deletion strictly inside .dockerlab/snapshots/.",
        "examples": [
            "dev snapshot delete my-site 20261225T120000Z-pre-migration --confirm my-site",
        ],
        "see_also": ["dev snapshot list", "dev guide snapshots"],
    },
    "service": {
        "summary": "Inspect, add, or remove optional project services (e.g., redis)",
        "description": "Safely toggles optional shared services in dockerlab.yml and syncs .env without overwriting app secrets or drivers.",
        "examples": [
            "dev service list my-app",
            "dev service add redis my-app",
            "dev service remove redis my-app",
            "dev service remove redis my-app --force",
        ],
        "see_also": ["dev guide services", "dev sync", "dev infra status"],
    },
    "service list": {
        "summary": "Show declared project services and live shared container status",
        "description": "Displays mariadb, postgres, and redis status in dockerlab.yml alongside Docker health status.",
        "examples": [
            "dev service list my-app",
        ],
        "see_also": ["dev service add", "dev service remove"],
    },
    "service add": {
        "summary": "Enable an optional shared service (redis) on an existing project",
        "description": "Updates dockerlab.yml, starts only the missing shared service if needed, registers PHP extension when applicable, syncs .env, and prints adapter hints.",
        "examples": [
            "dev service add redis my-app",
        ],
        "see_also": ["dev service list", "dev service remove", "dev guide services"],
    },
    "service remove": {
        "summary": "Disable an optional shared service (redis) safely",
        "description": "Checks src/.env for active Redis driver references (prints key names only, never values). Pass --force to override.",
        "examples": [
            "dev service remove redis my-app",
            "dev service remove redis my-app --force",
        ],
        "see_also": ["dev service list", "dev service add", "dev guide services"],
    },
    "list": {
        "summary": "List registered projects across all stacks",
        "description": "Displays registered projects from ~/.dockerlab/projects.json with live container state.",
        "examples": [
            "dev list",
            "dev list --state running",
            "dev list --stack wordpress",
        ],
        "see_also": ["dev status", "dev register"],
    },
    "status": {
        "summary": "Show detailed JSON status for a project (or list all)",
        "description": (
            "Prints JSON metadata for a single project (stack, state, runtime, webserver, db_engine, "
            "ports, and containers). Without a project name, lists all registered projects."
        ),
        "examples": [
            "dev status",
            "dev status my-site",
        ],
        "see_also": ["dev list", "dev logs"],
    },
    "logs": {
        "summary": "View container logs for a project or specific service",
        "description": "Shows recent Docker Compose logs for a project (default --tail 50).",
        "examples": [
            "dev logs my-app",
            "dev logs my-app app --tail 100",
            "dev logs my-site nginx --tail 30",
        ],
        "see_also": ["dev status", "dev exec"],
    },
    "exec": {
        "summary": "Execute a command inside a running project container",
        "description": "Runs a non-interactive command (`compose exec -T`) inside the specified service.",
        "examples": [
            "dev exec my-site php -- php -v",
            "dev exec my-api app -- ls -la",
        ],
        "see_also": ["dev run", "dev logs"],
    },
    "run": {
        "summary": "Run an adapter-defined hook for a project",
        "description": "Invokes a hook declared in the project's templates/<stack>/adapter.json manifest.",
        "examples": [
            "dev run my-site cron",
            "dev run my-laravel migrate",
            "dev run my-rust clean-target",
        ],
        "see_also": ["dev stacks", "dev guide stacks"],
    },
    "stacks": {
        "summary": "List available stack adapters discovered from templates/",
        "description": "Dynamically discovers every templates/<stack>/adapter.json and prints runtime, webservers, and ports.",
        "examples": [
            "dev stacks",
        ],
        "see_also": ["dev guide stacks", "dev create"],
    },
    "infra": {
        "summary": "Manage shared infrastructure (MariaDB, Redis, phpMyAdmin, PostgreSQL)",
        "description": (
            "Controls DockerLab's shared dockerlab-infra Compose stack on the external "
            "dockerlab-services network. Never passes -v when stopping."
        ),
        "examples": [
            "dev infra status",
            "dev infra up",
            "dev infra up --tools --postgres",
            "dev infra down",
        ],
        "see_also": ["dev guide db", "dev guide safety"],
    },
    "infra up": {
        "summary": "Start shared MariaDB and Redis (with optional profiles)",
        "description": "Starts core shared services and waits until healthchecks pass.",
        "examples": [
            "dev infra up",
            "dev infra up --tools",
            "dev infra up --postgres",
            "dev infra up --tools --postgres",
        ],
        "see_also": ["dev infra status", "dev infra down", "dev guide db"],
    },
    "infra down": {
        "summary": "Safely stop shared infrastructure services (never removes volumes)",
        "description": "Runs `docker compose --profile tools --profile postgres down` without -v.",
        "examples": [
            "dev infra down",
        ],
        "see_also": ["dev infra status", "dev guide safety"],
    },
    "infra status": {
        "summary": "Show running and health status of shared infrastructure containers",
        "description": "Inspects dockerlab-mariadb, dockerlab-redis, dockerlab-phpmyadmin, and dockerlab-postgres.",
        "examples": [
            "dev infra status",
        ],
        "see_also": ["dev infra up", "dev guide db"],
    },
    "images": {
        "summary": "Browse cached official Docker Hub tags (image-policy allowlist)",
        "description": "Queries pinned official tags allowed by infrastructure/image-policy.json with a 24h local cache (~/.dockerlab/cache/tags/).",
        "examples": [
            "dev images tags nginx",
            "dev images tags nginx --refresh",
            "dev images tags apache --limit 10 --json",
        ],
        "see_also": ["dev upgrade", "dev web switch", "dev guide upgrades"],
    },
    "images tags": {
        "summary": "List allowed official Docker Hub tags for a service (24h cache)",
        "description": "Reads ~/.dockerlab/cache/tags/<service>.json when fresh, or refreshes from Docker Hub with stale-cache fallback on network error.",
        "examples": [
            "dev images tags nginx",
            "dev images tags nginx --refresh",
            "dev images tags apache --limit 5",
        ],
        "see_also": ["dev upgrade", "dev web switch"],
    },
    "web": {
        "summary": "Switch project webserver (nginx <-> apache) with config test gate",
        "description": "Runs nginx -t / httpd -t on the target official image, warns about .htaccess rules when switching apache -> nginx, avoids restarting PHP, and rolls back on failure.",
        "examples": [
            "dev web switch my-site apache",
            "dev web switch my-site nginx --tag 1.30.9-alpine",
        ],
        "see_also": ["dev upgrade", "dev images tags", "dev guide upgrades"],
    },
    "web switch": {
        "summary": "Switch a project between nginx and apache without restarting PHP",
        "description": "Validates the target tag against image-policy.json, checks .htaccess parity, runs config test gate, switches only the web container, and rolls back automatically on failure.",
        "examples": [
            "dev web switch my-site apache",
            "dev web switch my-site nginx --tag 1.30.9-alpine",
        ],
        "see_also": ["dev upgrade web", "dev images tags", "dev guide profiles"],
    },
    "upgrade": {
        "summary": "Upgrade project components safely with rollback (web, php)",
        "description": "Upgrades pinned official web image tags (`web --tag`) or shared PHP runtime versions (`php --version`) with pre-flight checks and automatic rollback.",
        "examples": [
            "dev upgrade my-site web --tag 1.31.11-alpine",
            "dev upgrade my-site php --version 8.5",
            "dev upgrade my-laravel php --version 8.5 --force",
        ],
        "see_also": ["dev images tags", "dev web switch", "dev php check", "dev guide upgrades"],
    },
    "upgrade web": {
        "summary": "Upgrade a project's nginx/apache official image tag safely",
        "description": "Runs Config Test Gate (nginx -t / httpd -t) first, recreates ONLY the web container (--no-deps, PHP stays up), probes healthcheck, and automatically rolls back on failure.",
        "examples": [
            "dev upgrade my-site web --tag 1.31.11-alpine",
        ],
        "see_also": ["dev images tags", "dev web switch", "dev guide upgrades"],
    },
    "upgrade php": {
        "summary": "Upgrade a project's shared dockerlab/php version safely",
        "description": "Validates declared extensions and src/composer.json (require.php & ext-*) before touching live state, recreates only PHP services, verifies live PHP_MAJOR_MINOR + healthcheck, and rolls back automatically on failure.",
        "examples": [
            "dev upgrade my-site php --version 8.5",
            "dev upgrade my-laravel php --version 8.4 --force",
        ],
        "see_also": ["dev php list", "dev php check", "dev guide php", "dev guide upgrades"],
    },
    "php": {
        "summary": "Inspect shared dockerlab/php images and manage project extensions",
        "description": "Works across any PHP-based stack without creating per-project PHP images.",
        "examples": [
            "dev php list",
            "dev php check my-site",
            "dev php enable xdebug my-site",
            "dev php disable xdebug my-site",
        ],
        "see_also": ["dev guide php"],
    },
    "php list": {
        "summary": "List shared dockerlab/php images, versions, hashes, extensions, and projects",
        "description": "Shows installed dockerlab/php:* images, manifest hash prefixes, core count, optional extensions, and bound projects.",
        "examples": [
            "dev php list",
        ],
        "see_also": ["dev php check", "dev guide php"],
    },
    "php enable": {
        "summary": "Enable an extension in a project's dockerlab.yml",
        "description": "Verifies the extension exists in the shared image before updating dockerlab.yml and syncing .env.",
        "examples": [
            "dev php enable xdebug my-site",
            "dev php enable redis my-laravel",
        ],
        "see_also": ["dev php disable", "dev php check", "dev guide php"],
    },
    "php disable": {
        "summary": "Disable an extension in a project's dockerlab.yml",
        "description": "Removes the extension from dockerlab.yml (setting XDEBUG_MODE=off for xdebug) and syncs .env.",
        "examples": [
            "dev php disable xdebug my-site",
        ],
        "see_also": ["dev php enable", "dev restart", "dev guide php"],
    },
    "php check": {
        "summary": "Check a project's declared PHP extensions against the selected image",
        "description": "Compares runtimes.php.extensions in dockerlab.yml against live `php -m` output from the project's image.",
        "examples": [
            "dev php check my-site",
        ],
        "see_also": ["dev php list", "dev guide php"],
    },
    "cleanup": {
        "summary": "Safe cleanup of ephemeral DockerLab resources (alias: clean)",
        "description": (
            "Defaults to --dry-run. Reports stopped ephemeral containers, empty dlab-edge-* networks, "
            "dangling images, referenced custom images (protected across running, stopped, and archived "
            "projects), and refcount=0 unused custom images. Never removes volumes or shared DBs. "
            "Pass --execute --unused-images explicitly to remove refcount=0 custom tags (fail-safe protected)."
        ),
        "examples": [
            "dev clean --dry-run",
            "dev clean --execute",
            "dev clean --execute --unused-images",
            "dev cleanup --execute --containers --networks",
        ],
        "see_also": ["dev guide safety", "dev archive"],
    },
    "help": {
        "summary": "Display help for a command or subcommand",
        "description": "Equivalent to running `dev <command> [subcommand] --help`.",
        "examples": [
            "dev help",
            "dev help create",
            "dev help infra up",
            "dev help php enable",
        ],
        "see_also": ["dev --help", "dev guide --list"],
    },
    "guide": {
        "summary": "Show topic guides and dynamic per-stack guides",
        "description": (
            "Displays focused English reference guides for DockerLab workflows and dynamically "
            "discovered stack adapters (templates/<stack>/guide.md or auto-generated from adapter.json)."
        ),
        "examples": [
            "dev guide --list",
            "dev guide quickstart",
            "dev guide stacks",
            "dev guide rust",
            "dev guide --all | grep -i postgres",
            "dev guide safety --pager",
        ],
        "see_also": ["dev stacks", "dev --help"],
    },
    "completion": {
        "summary": "Generate shell tab-completion scripts (bash, zsh)",
        "description": (
            "Prints a fast, dependency-free tab-completion script to stdout powered by the hidden "
            "`dev __complete` handler (reads local manifests & registry only; never invokes Docker).\n\n"
            "Enable without sudo:\n"
            "  Bash (auto-loaded on Ubuntu): dev completion bash > ~/.local/share/bash-completion/completions/dev\n"
            "  Bash (current session):       source <(dev completion bash)\n"
            "  Zsh (current session):        source <(dev completion zsh)"
        ),
        "examples": [
            "dev completion bash",
            "dev completion bash > ~/.local/share/bash-completion/completions/dev",
            "dev completion zsh",
        ],
        "see_also": ["dev --help", "dev guide --list"],
    },
}


def format_root_help(*, color: bool = False) -> str:
    lines: list[str] = [
        f"{_fmt('dev', _BOLD + _CYAN, color)} — DockerLab multi-stack local development CLI ({CLI_VERSION})",
        "",
        f"{_fmt('USAGE:', _BOLD, color)}",
        "  dev [GLOBAL OPTIONS] <command> [options] [args]",
        "",
    ]
    for group_title, items in ROOT_COMMAND_GROUPS:
        lines.append(_fmt(f"{group_title}:", _BOLD, color))
        for name, summary in items:
            cmd_col = _fmt(f"{name:<12s}", _CYAN, color)
            lines.append(f"  {cmd_col} {summary}")
        lines.append("")

    lines.extend([
        _fmt("GLOBAL OPTIONS:", _BOLD, color),
        "  -h, --help      Show this help message and exit",
        "  -V, --version   Show CLI version, DockerLab path, and registry path",
        "      --no-color  Disable ANSI colors (also respects NO_COLOR env var)",
        "",
        _fmt("EXAMPLES:", _BOLD, color),
        "  dev stacks",
        "  dev create wordpress my-site --web nginx --runtime-version 8.4",
        "  dev create go my-api --db postgres",
        "  dev help infra up",
        "  dev guide quickstart",
        "",
        f"Run {_fmt('dev help <command>', _CYAN, color)} for command options or {_fmt('dev guide --list', _CYAN, color)} for guides.",
    ])
    return "\n".join(lines)


def format_epilog(key: str, *, color: bool = False) -> str:
    spec = COMMAND_SPECS.get(key) or {}
    parts: list[str] = []
    examples = spec.get("examples") or []
    if examples:
        parts.append(_fmt("EXAMPLES:", _BOLD, color))
        for ex in examples:
            parts.append(f"  {ex}")
    see_also = spec.get("see_also") or []
    if see_also:
        if parts:
            parts.append("")
        parts.append(f"{_fmt('SEE ALSO:', _BOLD, color)} {', '.join(see_also)}")
    return "\n".join(parts)


# ---------------- Dynamic Guides ----------------

def _guide_quickstart() -> str:
    return """# Quickstart Guide

1. Inspect available stacks and shared services:
   dev stacks
   dev infra status

2. Create a new project (choose any discovered stack and database engine):
   dev create wordpress my-site --web nginx --runtime-version 8.4
   dev create go my-api --db postgres
   dev create node my-web --db none

3. Check live status, logs, and run commands:
   dev list
   dev status my-api
   dev logs my-api app --tail 50
   dev exec my-api app -- ls -la

4. Stop daily work or archive a finished project cleanly:
   dev stop my-api                  # fast restart later
   dev archive my-api --dump-db     # frees runtime & edge network; keeps source & volumes
   dev restore my-api               # recreates runtime from shared images

5. Already have an existing non-Dockerized project (local folder or Git URL)?
   dev adopt ./my-existing-app --dry-run
   dev adopt ./my-existing-app --yes
   # See `dev guide adopt` for --spec, --import-db, --copy/--move, and SOURCE_DIR details.
"""


def _guide_stacks() -> str:
    adapters = discover_adapters()
    if not adapters:
        return "# Available Stacks\n\nNo stack adapters found in templates/."
    lines = [
        "# Available Stacks (discovered dynamically from templates/)",
        "",
        f"{'STACK':14s} {'RUNTIME':16s} {'WEBSERVERS':14s} {'DATABASES':22s} {'PORTS':18s} HOOKS",
    ]
    for stack, meta in adapters.items():
        rt = meta.get("default_runtime") or {}
        rt_s = f"{rt.get('name', 'none')}:{rt.get('version', '-')}"
        ws_s = ",".join(meta.get("allowed_webservers") or ["none"])
        def_db = meta.get("default_database") or "mariadb"
        all_db = meta.get("allowed_databases") or [def_db]
        db_s = f"{def_db} ({','.join(all_db)})"
        ports_s = ",".join(f"{p['name']}:{p['default']}" for p in (meta.get("ports") or [])) or "-"
        hooks_s = ",".join(sorted((meta.get("hooks") or {}).keys())) or "-"
        lines.append(f"{stack:14s} {rt_s:16s} {ws_s:14s} {db_s:22s} {ports_s:18s} {hooks_s}")
        caches = meta.get("shared_cache_volumes") or []
        if caches:
            cnames = ", ".join(f"{c['name']}:{c['mount']}" for c in caches)
            lines.append(f"  shared_cache_volumes: {cnames}")
    lines.extend([
        "",
        "Run `dev guide <stack>` for stack-specific notes and examples.",
        "Adding a new stack requires only templates/<stack>/adapter.json (optional guide.md).",
    ])
    return "\n".join(lines)


def _guide_db() -> str:
    return """# Database Engines & Shared Services Guide

DockerLab supports selecting the database engine per project via `--db` (alias: `--database`):
  --db mariadb    Shared MariaDB 11.8 (127.0.0.1:3306, utf8mb4, default for most stacks)
  --db postgres   Optional shared PostgreSQL 18 (127.0.0.1:5432, UTF8, off by default)
  --db none       No database provisioned; DB_* and DATABASE_URL stay empty

Key rules:
- Each stack declares `default_database` and `allowed_databases` in adapter.json.
  (For example, WordPress allows only `mariadb` and rejects `postgres`/`none` cleanly.)
- Isolated DBs and users/roles are created automatically by:
    infrastructure/database/scripts/create-project-db.sh      (MariaDB)
    infrastructure/database/scripts/create-project-pg-db.sh   (PostgreSQL)
- When `--db postgres` is chosen on `create`, `start`, `archive`, or `restore`, `dev` starts
  ONLY `dockerlab-postgres` without recreating already-healthy MariaDB/Redis/phpMyAdmin services.
- `dev archive --dump-db` chooses `mariadb-dump` or `pg_dump` from `db_engine`, stores the
  compressed dump with mode 0600, and records `db_engine` in `.dockerlab/archive-meta.json`.
- `dev restore --restore-db <file>` verifies `db_engine` matches before restoring.
- When `--db-version <tag>` is passed and differs from the shared default in
  `infrastructure/services.json`, DockerLab provisions an isolated per-project `local-db`
  container (attached only to `dlab-edge-<project>`, zero host ports) via:
    infrastructure/db-profiles/local-mariadb.yml
    infrastructure/db-profiles/local-postgres.yml
  PostgreSQL data mount path adapts automatically:
    <= 17 -> /var/lib/postgresql/data
    >= 18 -> /var/lib/postgresql
  MariaDB uses /var/lib/mysql. Per-project volume name: `dlab_<safe_name>_db_data`.
  (If `--db-version` matches the shared default, `mode: shared` is used automatically.)
- `dev archive --dump-db` and `dev snapshot` support both `shared` and `local` modes and record
  both `db_engine` and `db_mode` in metadata.
- For upgrading shared MariaDB/PostgreSQL services, see:
    documentation/operations/database-upgrade-guide.md
- To manage shared services manually:
    dev infra status
    dev infra up [--tools] [--postgres]
    dev infra down
"""


def _guide_profiles() -> str:
    return """# Webservers & Optional Compose Profiles Guide

`dockerlab.yml` is the single source of truth for a project's webserver and optional profiles.

Switching webserver (on stacks supporting nginx/apache):
1. Edit `webserver.type` in `<project>/dockerlab.yml` (`nginx` or `apache`).
2. Apply without rebuilding any image:
   dev sync <name>
   dev restart <name>

Enabling or disabling optional profiles (e.g. `vite`, `queue`, `scheduler`, `worker`):
1. Edit `profiles:` in `<project>/dockerlab.yml`:
     profiles: [worker]
   or:
     profiles: []
2. Apply cleanly (`dev restart` removes containers for disabled profiles without `-v`):
   dev sync <name>
   dev restart <name>

Root `.env` and `src/.env` secrets (`DB_PASSWORD`, `APP_KEY`, `APP_SECRET`, salts, and custom
user variables) are preserved on every `dev sync`.
"""


def _guide_lifecycle() -> str:
    return """# Project Lifecycle Guide

State flow: create -> configured/running <-> stopped -> archived -> restored -> deleted

- dev stop <name>
    Stops project containers across all profiles. Keeps stopped containers and all volumes
    for fast daily restarts via `dev start <name>`.

- dev archive <name> [--dump-db]
    Removes temporary containers and the empty `dlab-edge-<name>` network (verified: 0 containers
    left and edge network gone). Optionally writes a mode-0600 `*.sql.gz` dump and saves
    `.dockerlab/archive-meta.json` (including `db_engine`). Source code, `dockerlab.yml`, and
    all persistent volumes are preserved.

- dev restore <name> [--restore-db <file>] [--no-start]
    Checks port conflicts, optionally imports an explicit database dump (checking `db_engine`
    compatibility), and recreates containers from shared images.

- dev delete <name> --runtime-only --confirm <name>
    Removes only containers and the edge network; keeps source, database, and registry entry.

- dev delete <name> --purge-all --confirm <name>
    Removes runtime, project directory, and registry entry. Shared DB volumes and databases
    are NEVER deleted automatically.
"""


def _guide_php() -> str:
    return """# Shared PHP Runtime Guide

DockerLab keeps a minimal fixed set of shared PHP images (`dockerlab/php:8.3`, `8.4`, `8.5`)
with Composer and Xdebug installed (Xdebug defaults to `XDEBUG_MODE=off`).

Daily commands:
  dev php list                       # Table of images, versions, hashes, extensions, projects
  dev php check <project>            # Compare dockerlab.yml extensions vs live `php -m`
  dev php enable <ext> <project>     # Enable extension already present in shared image
  dev php disable <ext> <project>    # Remove extension from dockerlab.yml & sync .env

Enabling Xdebug:
  dev php enable xdebug <project>
  dev restart <project>
  # When done:
  dev php disable xdebug <project> && dev restart <project>

Adding a brand-new PHP extension (never create per-project images):
1. Add the extension to `infrastructure/php/manifests/extensions.json`.
2. Add its installer script under `infrastructure/php/extensions/<ext>.sh`.
3. Rebuild the same fixed tag:
     ./infrastructure/php/scripts/build.sh --keep-prev 8.3 8.4 8.5
     ./infrastructure/php/scripts/verify.sh
4. Recreate active projects (`dev restart <project>`).
"""


def _guide_safety() -> str:
    return """# DockerLab Safety Rules

Hard safety boundaries:
- NEVER run `docker compose down -v`, `docker volume prune`, `docker system prune -a`,
  `docker system prune --volumes`, or `docker builder prune`.
- Protected persistent volumes:
    dockerlab_mariadb_data, dockerlab_redis_data, dockerlab_postgres_data
- Protected shared cache volumes:
    declared per stack via `shared_cache_volumes` (e.g. Go mod/build cache, Cargo cache)
- Network isolation:
    * Webservers attach only to `dlab-edge-<project>` (never directly to `dockerlab-services`).
    * Published ports bind exclusively to `127.0.0.1`.
    * Localhost healthchecks bypass HTTP_PROXY / HTTPS_PROXY automatically.
- Safe cleanup:
    `dev clean --dry-run` (default) lists stopped ephemeral managed containers, empty
    `dlab-edge-*` (and legacy `dl-edge-*`) networks, and dangling images without deleting anything. Pass `--execute`
    only after reviewing the list.
- Secrets:
    Root `.env` and app `src/.env` (or `<SOURCE_DIR>/.env` for adopted projects) use mode 0600 and
    are gitignored. Never put admin DB passwords inside project directories.
    `dev adopt` backs up `<source>/.env` (`0600`) before first sync and validates `--spec` strictly
    with `yaml.safe_load` and a field allowlist (never executes scripts from untrusted repos).
"""


def _guide_snapshots() -> str:
    return """# Online Database Snapshots Guide

Snapshots live in `<project>/.dockerlab/snapshots/` (mode 0600) and survive `dev archive`.
They run online without stopping or restarting project containers (MariaDB & PostgreSQL).

Commands:
  dev snapshot create <name> [--label <slug>]
  dev snapshot list <name>
  dev snapshot restore <name> <id-or-path> --confirm <name>
  dev snapshot delete <name> <id-or-path> --confirm <name>

Safety guarantees:
- Labels match `^[a-zA-Z0-9_-]{1,32}$`.
- Paths outside `<project>/.dockerlab/snapshots/` (e.g. `../`) are rejected.
- Restore verifies both `db_engine` compatibility and SHA-256 checksum before importing.
- Each `.meta.json` records `git_branch` and `git_commit` if `src/.git` exists.
"""


def _guide_services() -> str:
    return """# Optional Project Services Guide

Toggle shared services such as Redis mid-project without rebuilding images or overwriting secrets:
  dev service list <name>
  dev service add redis <name>
  dev service remove redis <name> [--force]

Behavior:
- `add redis` enables `services.redis.enabled: true` in `dockerlab.yml`, starts only
  `dockerlab-redis` if unhealthy, registers the `redis` PHP extension if present in the image,
  syncs `.env` / `src/.env` (preserving `APP_KEY`, `APP_SECRET`, and `DB_PASSWORD`), and prints
  non-destructive hints from `adapter.json` (`service_hints.redis`).
- `remove redis` checks `src/.env` for active Redis driver references (reporting key names
  only, never secret values) and aborts unless `--force` is provided.
"""


def _guide_upgrades() -> str:
    return """# Safe Webserver Upgrades & Switching Guide

New WordPress and Laravel projects mount shared read-only configs from
`infrastructure/{nginx,apache}/` onto official pinned `nginx:*-alpine` and `httpd:*-alpine` images.

Commands:
  dev images tags nginx [--refresh]
  dev images tags apache [--refresh]
  dev upgrade <project> web --tag <tag>
  dev upgrade <project> php --version <8.x> [--force]
  dev web switch <project> <nginx|apache> [--tag <tag>]

Safety guarantees:
- Web: only tags matching `infrastructure/image-policy.json` are accepted (never arbitrary image refs).
- Web: Config Test Gate runs `nginx -t` / `httpd -t` in a temporary container BEFORE touching live state.
- Web: only the web container is recreated (`--no-deps`); PHP-FPM keeps running uninterrupted.
- PHP: verifies local `dockerlab/php:<8.x>` exists (no auto pull/build), checks declared extensions and
  `src/composer.json` (`require.php` & `ext-*`), recreates only PHP services, and checks live `PHP_MAJOR_MINOR`.
- Automatic rollback restores `dockerlab.yml`, `.env`, and the previous container on failure.
- Switching `apache -> nginx` warns when active `.htaccess` rules are detected.
- Legacy projects using baked `dockerlab/{nginx,apache}:stable` images are safely refused.
"""


def _guide_adopt() -> str:
    return """# Adopting Existing Projects (`dev adopt`)

Bring non-Dockerized projects (local directory or Git URL) into DockerLab without custom images
and without polluting the project's `.git` repository.

## Source Modes
- In-place (default for local directories): links `<wrapper>/.env` via `SOURCE_DIR` and records
  `source_dir` in `dockerlab.yml`. The original directory and `.git` stay untouched.
- `--copy`: copies the local directory into `<wrapper>/src/` (original untouched).
- `--move`: moves the local directory into `<wrapper>/src/` (requires confirmation or `--yes`).
- Git URL (`https://`, `http://`, `ssh://`, `git@`, `file://`): clones into a temporary staging dir
  under `~/.dockerlab/tmp/`, detects the stack, then moves the repo to `<projects_dir>/<name>/src`
  (falling back to `~/Projects/adopted/` only if undetected). (`--copy`/`--move` rejected for URLs.)

## Data-Driven Detection & Inspection
- `detect` rules in `templates/*/adapter.json` score candidate stacks (e.g., `laravel` outranks
  `node` for hybrid Laravel + Inertia/React/Vite repositories).
- Each adapter's read-only `inspect` hook returns JSON hints (`require.php`, `require.ext-*`,
  Vite/frontend packages, `DB_CONNECTION`, Redis drivers, WordPress version) without printing
  any secret values.

## Optional Spec File (`--spec <file>` or embedded `dockerlab.yml` / `.dockerlab.yml`)
- Parsed ONLY with `yaml.safe_load` against a strict allowlist:
  `stack`, `name`, `runtime_version`, `webserver` (`type`, `tag`), `database` (`engine`, `version`),
  `services.redis.enabled`, `profiles`, `ports`, `app_version`.
- Unknown or unsafe fields (`image`, `command`, `shell`, `volumes`, traversal/metacharacters)
  are rejected immediately (`exit=1`).
- Precedence: CLI flags > spec file > adapter inspect suggestions > adapter defaults.

## Safety, `.env` Backup, DB Import & Compatibility
- Before first sync, `<source>/.env` is backed up to `<wrapper>/.dockerlab/adopted-env-backup-*.env`
  with mode `0600`. App secrets (`APP_KEY`, `APP_SECRET`, custom keys) are preserved.
  Pass `--no-env-sync` to leave `<source>/.env` untouched.
- `--import-db <file.sql|.sql.gz>` streams a SQL dump after DB creation (shared or `local-db`).
- `--install-deps` runs the adapter installer only when explicitly requested.
- `SOURCE_DIR` works seamlessly with `dev snapshot` (`.git` metadata), `dev web switch`
  (`.htaccess` checks), `dev service remove redis`, and `dev upgrade php` (`composer.json`).
- Existing v1/v2 projects without `source_dir` continue defaulting to `./src`.

## Common Examples
  dev adopt ./my-app --dry-run                          # detect, inspect & print JSON plan
  dev adopt ./my-app --yes                              # attach in-place via SOURCE_DIR
  dev adopt ./my-app --profile vite --import-db d.sql.gz --yes
  dev adopt https://github.com/org/repo.git --branch main --yes
  dev adopt ./my-wp-site --copy --yes
  dev adopt ./my-app --spec adopt-spec.yml --dry-run
"""


GENERIC_GUIDES: dict[str, tuple[str, Callable[[], str]]] = {
    "quickstart": ("First project from zero to browser", _guide_quickstart),
    "adopt":      ("Adopt local or Git projects via SOURCE_DIR, --spec & --import-db", _guide_adopt),
    "stacks":     ("Live table of all discovered stack adapters", _guide_stacks),
    "db":         ("Selecting --db mariadb|postgres|none and dump/restore", _guide_db),
    "snapshots":  ("Online MariaDB/PostgreSQL snapshots with SHA-256 verification", _guide_snapshots),
    "services":   ("Adding or removing optional services like Redis safely", _guide_services),
    "profiles":   ("Switching webservers and optional Compose profiles", _guide_profiles),
    "upgrades":   ("Official web image policy, tag cache, web switch & rollback", _guide_upgrades),
    "lifecycle":  ("stop vs archive vs restore vs delete", _guide_lifecycle),
    "php":        ("Shared dockerlab/php images and extensions", _guide_php),
    "safety":     ("Protected volumes, isolation, and safe cleanup", _guide_safety),
}


def render_stack_guide(adapter: dict[str, Any]) -> str:
    """Render templates/<stack>/guide.md if present, else auto-generate from adapter.json."""
    stack = str(adapter["stack"])
    guide_path = Path(adapter["_dir"]) / "guide.md"
    if guide_path.is_file():
        return guide_path.read_text(encoding="utf-8").strip()

    rt = adapter.get("default_runtime") or {}
    ws = ", ".join(adapter.get("allowed_webservers") or ["none"])
    def_db = adapter.get("default_database") or "mariadb"
    all_db = ", ".join(adapter.get("allowed_databases") or [def_db])
    ports = ", ".join(f"{p['name']}:{p['default']}" for p in (adapter.get("ports") or [])) or "none"
    modes = ", ".join(adapter.get("modes") or ["empty"])
    hooks = ", ".join(sorted((adapter.get("hooks") or {}).keys())) or "none"
    caches = adapter.get("shared_cache_volumes") or []

    lines = [
        f"# Stack Guide: {stack}",
        "",
        adapter.get("description") or f"Modular DockerLab adapter for {stack}.",
        "",
        "## Defaults (from adapter.json)",
        f"- Runtime:       {rt.get('name', 'none')}:{rt.get('version', '-')}",
        f"- Webservers:    {ws} (default: {adapter.get('default_webserver', 'none')})",
        f"- Databases:     {all_db} (default: {def_db})",
        f"- Ports:         {ports}",
        f"- Modes:         {modes} (default: {adapter.get('default_mode', 'empty')})",
        f"- Healthcheck:   {(adapter.get('healthcheck') or {}).get('path', 'none')}",
        f"- Hooks:         {hooks}",
    ]
    if caches:
        lines.append("- Shared caches:")
        for c in caches:
            lines.append(f"    {c['name']} -> {c['mount']}")
    lines.extend([
        "",
        "## Common Commands",
        f"  dev create {stack} my-{stack}-app --db {def_db}",
        f"  dev status my-{stack}-app",
        f"  dev logs my-{stack}-app --tail 50",
        f"  dev archive my-{stack}-app --dump-db",
    ])
    return "\n".join(lines)


def list_guide_topics() -> list[tuple[str, str, str]]:
    topics: list[tuple[str, str, str]] = []
    for name, (desc, _) in GENERIC_GUIDES.items():
        topics.append((name, "general", desc))
    for stack, meta in discover_adapters().items():
        topics.append((stack, "stack", str(meta.get("description") or f"Guide for stack '{stack}'")))
    return topics


def render_guide_list(*, color: bool = False) -> str:
    lines = [_fmt("AVAILABLE GUIDE TOPICS:", _BOLD, color), ""]
    lines.append(_fmt("  General:", _BOLD, color))
    for name, (desc, _) in GENERIC_GUIDES.items():
        lines.append(f"    {_fmt(f'{name:<14s}', _CYAN, color)} {desc}")
    adapters = discover_adapters()
    if adapters:
        lines.append("")
        lines.append(_fmt("  Stacks (discovered dynamically from templates/):", _BOLD, color))
        for stack, meta in adapters.items():
            desc = str(meta.get("description") or f"Guide for stack '{stack}'")
            has_md = (Path(meta["_dir"]) / "guide.md").is_file()
            tag = "" if has_md else " [auto]"
            lines.append(f"    {_fmt(f'{stack:<14s}', _CYAN, color)} {desc}{tag}")
    lines.extend([
        "",
        "Usage: dev guide <topic> [--pager]  |  dev guide --all",
    ])
    return "\n".join(lines)


def render_guide(
    topic: str | None = None,
    *,
    list_only: bool = False,
    show_all: bool = False,
    color: bool = False,
) -> tuple[int, str]:
    if list_only or (not topic and not show_all):
        return 0, render_guide_list(color=color)

    if show_all:
        sections: list[str] = []
        for name, (_, fn) in GENERIC_GUIDES.items():
            sections.append(fn().strip())
        for _, meta in discover_adapters().items():
            sections.append(render_stack_guide(meta).strip())
        return 0, ("\n\n" + ("-" * 72) + "\n\n").join(sections)

    assert topic is not None
    key = topic.strip().lower()
    if key in GENERIC_GUIDES:
        return 0, GENERIC_GUIDES[key][1]().strip()
    adapters = discover_adapters()
    if key in adapters:
        return 0, render_stack_guide(adapters[key]).strip()

    avail = ", ".join(t[0] for t in list_guide_topics())
    return 2, f"[ERROR] Unknown guide topic '{topic}'.\nAvailable topics: {avail}"


def maybe_page(text: str, use_pager: bool) -> None:
    if use_pager and sys.stdout.isatty() and shutil.which("less"):
        subprocess.run(["less", "-RFX"], input=text + "\n", text=True, check=False)
    else:
        print(text)
