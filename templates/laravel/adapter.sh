#!/usr/bin/env bash
set -euo pipefail

# Laravel adapter hooks for DockerLab `dev` CLI.
# Keeps all Laravel-specific logic (src/.env sync, Composer create-project, artisan, Vite) outside cli/core/.

HOOK="${1:-}"
PROJ="${DL_PROJECT_PATH:-$(pwd)}"
MODE="${DL_CREATE_MODE:-fresh}"
HOST_UID="${DL_HOST_UID:-$(id -u)}"
HOST_GID="${DL_HOST_GID:-$(id -g)}"

read_root_env() {
    local key="$1"
    local def="${2:-}"
    if [[ -f "${PROJ}/.env" ]]; then
        local val
        val="$(grep -E "^${key}=" "${PROJ}/.env" | tail -n 1 | cut -d= -f2- || true)"
        if [[ -n "${val}" ]]; then
            printf '%s' "${val}"
            return 0
        fi
    fi
    printf '%s' "${def}"
}

compose_exec_php() {
    local prof
    prof="$(read_root_env COMPOSE_PROFILES nginx)"
    local args=(-f "${PROJ}/compose.yml" --env-file "${PROJ}/.env")
    IFS=',' read -r -a parr <<< "${prof}"
    for p in "${parr[@]}"; do
        [[ -n "${p}" ]] && args+=(--profile "${p}")
    done
    docker compose "${args[@]}" exec -T php "$@"
}

sync_src_env() {
    local app_env="${PROJ}/src/.env"
    if [[ ! -f "${app_env}" ]]; then
        if [[ -f "${PROJ}/src/.env.example" ]]; then
            cp "${PROJ}/src/.env.example" "${app_env}"
        else
            return 0
        fi
    fi

    # Update ONLY infra keys inside src/.env, preserving APP_KEY and all custom user variables.
    python3 - "${PROJ}/.env" "${app_env}" <<'PY'
import os, sys

root_env_path, app_env_path = sys.argv[1], sys.argv[2]

def read_kv(p):
    d = {}
    if not os.path.isfile(p):
        return d
    for raw in open(p, encoding="utf-8"):
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        d[k.strip()] = v.strip()
    return d

r = read_kv(root_env_path)
db_engine = (r.get("DB_ENGINE") or ("postgres" if r.get("DB_PORT") == "5432" else "mariadb")).strip().lower()
if db_engine == "postgres":
    db_updates = {
        "DB_CONNECTION": "pgsql",
        "DB_HOST": r.get("DB_HOST", "postgres"),
        "DB_PORT": r.get("DB_PORT", "5432"),
        "DB_DATABASE": r.get("DB_NAME", ""),
        "DB_USERNAME": r.get("DB_USER", ""),
        "DB_PASSWORD": r.get("DB_PASSWORD", ""),
    }
elif db_engine == "none":
    db_updates = {
        "DB_CONNECTION": "",
        "DB_HOST": "",
        "DB_PORT": "",
        "DB_DATABASE": "",
        "DB_USERNAME": "",
        "DB_PASSWORD": "",
    }
else:
    db_updates = {
        "DB_CONNECTION": "mysql",
        "DB_HOST": r.get("DB_HOST", "mariadb"),
        "DB_PORT": r.get("DB_PORT", "3306"),
        "DB_DATABASE": r.get("DB_NAME", ""),
        "DB_USERNAME": r.get("DB_USER", ""),
        "DB_PASSWORD": r.get("DB_PASSWORD", ""),
    }

updates = {
    "APP_URL": r.get("APP_URL", f"http://127.0.0.1:{r.get('APP_PORT', '8083')}"),
    **db_updates,
    "REDIS_CLIENT": "phpredis",
    "REDIS_HOST": r.get("REDIS_HOST", "redis"),
    "REDIS_PORT": r.get("REDIS_PORT", "6379"),
    "REDIS_PASSWORD": r.get("REDIS_PASSWORD", ""),
    "REDIS_DB": r.get("REDIS_DATABASE", "0"),
    "REDIS_CACHE_DB": r.get("REDIS_DATABASE", "0"),
    "REDIS_PREFIX": r.get("REDIS_PREFIX", ""),
}

lines = open(app_env_path, encoding="utf-8").read().splitlines()
out = []
seen = set()
for line in lines:
    stripped = line.strip()
    if stripped and not stripped.startswith("#") and "=" in stripped:
        key = stripped.split("=", 1)[0].strip()
        if key in updates:
            out.append(f"{key}={updates[key]}")
            seen.add(key)
            continue
    out.append(line)

missing = [k for k in updates if k not in seen]
if missing:
    if out and out[-1] != "":
        out.append("")
    for k in missing:
        out.append(f"{k}={updates[k]}")

tmp = app_env_path + ".tmp"
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(out) + "\n")
os.chmod(tmp, 0o600)
os.replace(tmp, app_env_path)
PY
    chown "${HOST_UID}:${HOST_GID}" "${app_env}" 2>/dev/null || true
    echo "[laravel] Synchronized infra keys into src/.env (APP_KEY and custom keys preserved, mode 0600)."
}

case "${HOOK}" in
    post_create)
        mkdir -p "${PROJ}/src"
        chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
        if [[ "${MODE}" == "fresh" ]]; then
            PHP_VER="$(read_root_env PHP_VERSION 8.4)"
            echo "[laravel] Installing fresh Laravel into ${PROJ}/src via dockerlab/php:${PHP_VER} ..."
            # Do NOT inject host 127.0.0.1 proxy vars into bridge containers;
            # Docker Desktop routes outbound HTTPS transparently.
            docker run --rm \
                --user "${HOST_UID}:${HOST_GID}" \
                -e COMPOSER_HOME=/tmp/.composer \
                -e HOME=/tmp \
                -v "${PROJ}/src:/app" \
                -w /app \
                --entrypoint composer \
                "dockerlab/php:${PHP_VER}" \
                create-project --prefer-dist --no-interaction laravel/laravel /app
            sync_src_env
            # Generate APP_KEY if empty
            if grep -qE '^APP_KEY=\s*$' "${PROJ}/src/.env"; then
                docker run --rm \
                    --user "${HOST_UID}:${HOST_GID}" \
                    -v "${PROJ}/src:/var/www/html" \
                    -w /var/www/html \
                    --entrypoint php \
                    "dockerlab/php:${PHP_VER}" \
                    artisan key:generate --ansi
            fi
            mkdir -p "${PROJ}/src/storage/framework/"{cache,sessions,views} "${PROJ}/src/storage/logs" "${PROJ}/src/bootstrap/cache"
            chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src/storage" "${PROJ}/src/bootstrap/cache"
            echo "[laravel] Fresh Laravel ready (owner ${HOST_UID}:${HOST_GID})."
        else
            echo "[laravel] Empty src/ prepared (owner ${HOST_UID}:${HOST_GID}). Clone your repo into src/ and run: dev sync ${DL_PROJECT_NAME:-<name>}"
        fi
        ;;
    sync_env)
        sync_src_env
        ;;
    post_start)
        if [[ -n "${DL_APP_PORT:-}" ]]; then
            echo "[laravel] App URL: http://127.0.0.1:${DL_APP_PORT}"
        fi
        PROF="$(read_root_env COMPOSE_PROFILES '')"
        if [[ ",${PROF}," == *",vite,"* ]]; then
            echo "[laravel] Vite HMR: http://127.0.0.1:$(read_root_env VITE_PORT 5173)"
        fi
        echo "[laravel] Useful hooks: dev run ${DL_PROJECT_NAME:-<name>} migrate | optimize-clear | test | npm-build"
        ;;
    migrate)
        compose_exec_php php artisan migrate
        ;;
    optimize-clear)
        compose_exec_php php artisan optimize:clear
        ;;
    test)
        compose_exec_php php artisan test
        ;;
    tinker)
        prof="$(read_root_env COMPOSE_PROFILES nginx)"
        args=(-f "${PROJ}/compose.yml" --env-file "${PROJ}/.env")
        IFS=',' read -r -a parr <<< "${prof}"
        for p in "${parr[@]}"; do [[ -n "${p}" ]] && args+=(--profile "${p}"); done
        docker compose "${args[@]}" exec php php artisan tinker
        ;;
    npm-build)
        NODE_IMG="$(read_root_env NODE_IMAGE node:24.24.0-alpine)"
        docker run --rm \
            --user "${HOST_UID}:${HOST_GID}" \
            -e npm_config_cache=/tmp/.npm \
            -e HOME=/tmp \
            -v "${PROJ}/src:/var/www/html" \
            -w /var/www/html \
            "${NODE_IMG}" npm run build
        ;;
    *)
        echo "[laravel] Unknown hook: ${HOOK}" >&2
        exit 1
        ;;
esac
