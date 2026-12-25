# DockerLab

**English** | [فارسی](./README.fa.md)

A modular, local Docker development infrastructure and dependency-free multi-stack CLI (`dev`) built to run dozens of projects over time **without image explosion, port collisions, or accidental data loss**.

- **One shared runtime image per stack/version** — projects reuse canonical images and override configuration at runtime via `dockerlab.yml` and mode-`0600` `.env` files.
- **Zero-hardcode adapter architecture** — adding a new language or framework requires only a folder in `templates/<stack>/` with `adapter.json`.
- **Safe archival lifecycle** — `dev archive --dump-db` tears down ephemeral containers and edge networks while preserving source code, configs, and database volumes.
- **Built-in help, guides, and fast tab completion** — English `dev --help` / `dev help` / `dev guide` plus Bash/Zsh completion powered by `dev __complete` (zero Docker calls during Tab).

---

## Architecture Overview

```mermaid
flowchart TB
  Host["Host / Browser (127.0.0.1 only)"] --> Edge["Per-Project Edge Network (dl-edge-&lt;name&gt;)"]
  Edge --> Web["Nginx / Apache (optional, PHP-free)"]
  Edge --> App["Project Runtime (PHP / Python / Node / Go / Rust)"]
  App --> Svc["Shared Services Network (dockerlab-services)"]
  Svc --> MariaDB["MariaDB 11.8 LTS (:3306)"]
  Svc --> Redis["Redis 7.4 (:6379)"]
  Svc --> PG["PostgreSQL 18 (:5432, optional)"]
  Svc --> PMA["phpMyAdmin (:8091, optional)"]
```

- **Shared infrastructure** lives in `infrastructure/compose.yml` (`dockerlab-infra`).
- **Per-project runtime** connects webservers only to `dl-edge-<project>` and apps to `dockerlab-services` for isolated DB/Redis access.
- **Project registry** lives outside Git at `~/.dockerlab/projects.json` (atomic locked writes) to prevent port conflicts across all stacks.

---

## Supported Stacks

All 6 stacks below are discovered dynamically from `templates/*/adapter.json` and have been live-tested end-to-end:

| Stack | Pinned Runtime Image | Webserver | Databases (`--db`) | Default Port | Highlights |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`wordpress`** | `dockerlab/php:{8.3,8.4,8.5}` | `nginx` / `apache` | `mariadb` | `8081` | External `wp-config.docker.php`, `cron` hook, Redis Object Cache ready |
| **`laravel`** | `dockerlab/php:{8.3,8.4,8.5}` | `nginx` / `apache` | `mariadb`, `postgres`, `none` | `8083` (+ Vite `5173`) | Optional `vite`, `queue`, `scheduler` profiles; preserves `APP_KEY` |
| **`python`** | `python:3.13.18-slim-bookworm` | `none` | `mariadb`, `postgres`, `none` | `8000` | Per-project `./src/.venv` (`1000:1000`), optional `worker` profile |
| **`node`** | `node:24.24.0-alpine` | `none` | `mariadb`, `postgres`, `none` | `3000` | `node --watch` hot-reload, optional `worker`, great for APIs & Vite frontends |
| **`go`** | `golang:1.27.5-alpine` | `none` | `mariadb`, `postgres`, `none` | `8080` | Shared mod/build cache volumes (`1000:1000`), optional `worker` profile |
| **`rust`** | `rust:1.100.1-bookworm` | `none` | `mariadb`, `postgres`, `none` | `8084` | Shared Cargo cache (`1000:1000`), per-project `src/target` + `clean-target` hook |

---

## Shared Infrastructure Services

| Service | Pinned Image | Port (localhost only) | Volume | Default |
| :--- | :--- | :---: | :--- | :---: |
| **MariaDB** | `mariadb:11.8.10` | `127.0.0.1:3306` | `dockerlab_mariadb_data` | Enabled |
| **Redis** | `redis:7.4.12-alpine` | `127.0.0.1:6379` | `dockerlab_redis_data` | Enabled |
| **phpMyAdmin** | `phpmyadmin:5.2.3-apache` | `127.0.0.1:8091` | — | `--profile tools` |
| **PostgreSQL** | `postgres:18.7-alpine` | `127.0.0.1:5432` | `dockerlab_postgres_data` | `--profile postgres` |

---

## Quickstart

### Prerequisites
- Docker Engine with Compose v2 (Docker Desktop or native Linux; WSL2 Ubuntu supported)
- Python 3.10+ (uses standard library + `PyYAML`)
- Bash 4/5 (optional Zsh for Zsh tab completion)

### 1. Clone and initialize shared infrastructure
```bash
git clone <YOUR_REPO_URL> ~/DockerLab
cd ~/DockerLab

# Create local infrastructure/.env (mode 0600, gitignored) with strong random passwords
cp infrastructure/.env.example infrastructure/.env
chmod 600 infrastructure/.env
# Edit infrastructure/.env and replace all REPLACE_WITH_* placeholders

# Create the external shared network once
docker network create \
  --label com.dockerlab.managed=true \
  --label com.dockerlab.role=shared-services \
  dockerlab-services

# Build canonical shared PHP & webserver images (only needed for PHP stacks)
./infrastructure/php/scripts/build.sh 8.3 8.4 8.5
docker compose -f infrastructure/nginx/docker-compose.yml build
docker compose -f infrastructure/apache/docker-compose.yml build
```

### 2. Link the `dev` CLI and enable Tab Completion (no `sudo`)
```bash
mkdir -p ~/.local/bin ~/.local/share/bash-completion/completions
ln -sfn ~/DockerLab/cli/dev ~/.local/bin/dev
dev completion bash > ~/.local/share/bash-completion/completions/dev

# Load completion in your current Bash shell (new shells load it automatically on Ubuntu)
source <(dev completion bash)
# For Zsh:
# source <(dev completion zsh)
```

### 3. Create and manage your first project
```bash
dev infra up                                         # Start MariaDB + Redis
dev stacks                                           # Discover all available adapters
dev create wordpress my-site --web nginx --runtime-version 8.4
dev create go my-api --db postgres
dev create node my-web --db none

dev list                                             # View all projects across stacks
dev logs my-api app --tail 50
dev archive my-api --dump-db                         # Free runtime; keep source & volumes
dev restore my-api                                   # Recreate from shared images
```

### 4. Explore built-in help and guides
```bash
dev --help
dev --version
dev help infra up
dev guide --list
dev guide quickstart
dev guide stacks
dev guide rust
```

---

## Extending DockerLab With a New Stack

No changes to `cli/` are required. Add a directory `templates/<stack>/` containing:
1. `adapter.json` — runtime, `allowed_webservers`, `default_database` / `allowed_databases`, `ports`, optional `shared_cache_volumes`, `secrets`, `modes`, `healthcheck`, and `hooks`.
2. `compose.yml`, `dockerlab.yml`, `.env.example`, and `.gitignore`.
3. `adapter.sh` *(optional, `chmod +x`)* — stack-specific lifecycle hooks (`post_create`, `sync_env`, `post_start`, custom `dev run` hooks).
4. `guide.md` *(optional)* — custom English text displayed by `dev guide <stack>` (otherwise auto-generated from `adapter.json`).

It immediately appears in `dev stacks`, `dev create`, `dev guide`, and Bash/Zsh tab completion.

---

## Safety Guarantees

- **No destructive defaults:** `dev` never executes `docker compose down -v`, `docker volume prune`, `docker system prune -a`, or `docker builder prune`.
- **Protected volumes:** `dockerlab_mariadb_data`, `dockerlab_redis_data`, `dockerlab_postgres_data`, and shared cache volumes are preserved across stop/archive/delete/cleanup.
- **Safe cleanup:** `dev clean` defaults to `--dry-run` and only targets stopped ephemeral managed containers, empty `dl-edge-*` networks, and dangling images.
- **Secrets isolation:** `.env` files are gitignored and written atomically with mode `0600`.
- **Explicit confirmation:** `dev delete` always requires `--confirm <name>`.

Read [DOCKER_SAFETY.md](./DOCKER_SAFETY.md) and [AGENTS.md](./AGENTS.md) for the full safety contract.

---

## Documentation Index

- **[Full Documentation Index (Persian)](./documentation/README.md)**
- **[`dev` CLI Reference](./documentation/cli/README.md)**
- **[Architecture & Lifecycle Decisions](./documentation/architecture/runtime-and-cli-readiness.md)**
- **[Safety Rules](./DOCKER_SAFETY.md)**
- **Stack Guides:** [WordPress](./templates/wordpress/README.md) · [Laravel](./templates/laravel/README.md) · [Python](./templates/python/README.md) · [Node.js](./templates/node/README.md) · [Go](./templates/go/README.md) · [Rust](./templates/rust/README.md)
- **Archived Legacy Files:** [archive/legacy-php-profiles/](./archive/legacy-php-profiles/README.md)

---

## License

Released under the [MIT License](./LICENSE) — Copyright (c) 2026 AliReza Jafari.
