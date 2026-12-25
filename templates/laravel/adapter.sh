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

resolve_src_dir() {
    local raw="${DL_SOURCE_DIR:-$(read_root_env SOURCE_DIR '')}"
    if [[ -z "${raw}" || "${raw}" == "./src" || "${raw}" == "src" ]]; then
        printf '%s' "${PROJ}/src"
    elif [[ "${raw}" == /* ]]; then
        printf '%s' "${raw}"
    else
        printf '%s' "${PROJ}/${raw}"
    fi
}
SRC_DIR="$(resolve_src_dir)"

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
    local app_env="${SRC_DIR}/.env"
    if [[ ! -f "${app_env}" ]]; then
        if [[ -f "${SRC_DIR}/.env.example" ]]; then
            cp "${SRC_DIR}/.env.example" "${app_env}"
        elif [[ -f "${SRC_DIR}/.env.local" || -f "${SRC_DIR}/.env.dist" ]]; then
            local src_fallback=".env.dist"
            [[ -f "${SRC_DIR}/.env.local" ]] && src_fallback=".env.local"
            cp "${SRC_DIR}/${src_fallback}" "${app_env}"
            chmod 600 "${app_env}"
            chown "${HOST_UID}:${HOST_GID}" "${app_env}" 2>/dev/null || true
            echo "[WARN] [laravel] No .env.example found; copied ${src_fallback} -> .env (mode 0600)." >&2
            if grep -qE '^APP_KEY=[^[:space:]]+' "${app_env}"; then
                echo "[WARN] [laravel] Copied ${src_fallback} contains a pre-populated APP_KEY. Consider running 'php artisan key:generate' to rotate it." >&2
            fi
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
    inspect)
        python3 - "${SRC_DIR}" <<'PY'
import json, re, sys
from pathlib import Path

src = Path(sys.argv[1])
notes, warnings, profiles = [], [], []
req_php, req_exts = None, []
laravel_major = None
suggested_db = "mariadb"
suggested_redis = False

comp_path = src / "composer.json"
if comp_path.is_file():
    try:
        comp = json.loads(comp_path.read_text(encoding="utf-8", errors="ignore"))
        req = comp.get("require") or {}
        if isinstance(req.get("php"), str):
            req_php = req["php"].strip()
            notes.append(f"composer.json require.php: {req_php}")
        lf_spec = req.get("laravel/framework")
        if isinstance(lf_spec, str):
            m = re.search(r"(\d+)", lf_spec)
            if m:
                laravel_major = int(m.group(1))
        req_exts = sorted(k[4:] for k in req if isinstance(k, str) and k.startswith("ext-"))
        if req_exts:
            notes.append(f"composer.json required extensions: {', '.join(req_exts)}")
    except Exception as exc:
        warnings.append(f"Could not parse composer.json: {exc}")

pkg_path = src / "package.json"
if pkg_path.is_file():
    try:
        pkg = json.loads(pkg_path.read_text(encoding="utf-8", errors="ignore"))
        deps = {}
        deps.update(pkg.get("dependencies") or {})
        deps.update(pkg.get("devDependencies") or {})
        matched = [k for k in ("vite", "react", "@inertiajs/react", "vue", "@inertiajs/vue3", "tailwindcss") if k in deps]
        if matched:
            notes.append(f"Frontend deps detected in package.json: {', '.join(matched)}")
        if "vite" in deps:
            profiles.append("vite")
    except Exception as exc:
        warnings.append(f"Could not parse package.json: {exc}")

# Read ONLY non-secret driver hint keys from .env (or template fallback; NEVER print secret values!)
env_path = src / ".env"
env_scan_path = env_path
if not env_scan_path.is_file():
    for cand in (".env.example", ".env.local", ".env.dist"):
        cp = src / cand
        if cp.is_file():
            env_scan_path = cp
            if cand != ".env.example":
                warnings.append(f"No .env.example found; fallback candidate '{cand}' will be copied to .env (mode 0600) on sync.")
            break
env_keys_hint = []
if env_scan_path.is_file():
    kv = {}
    has_nonempty_app_key = False
    for raw in env_scan_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        kn = k.strip()
        vv = v.strip().strip('"').strip("'")
        if kn == "APP_KEY" and vv:
            has_nonempty_app_key = True
        kv[kn] = vv.lower()
    if not env_path.is_file() and env_scan_path.name in (".env.local", ".env.dist") and has_nonempty_app_key:
        warnings.append(f"'{env_scan_path.name}' contains a pre-populated APP_KEY; consider running 'php artisan key:generate' after adoption.")
    if laravel_major is not None and laravel_major >= 11 and "CACHE_DRIVER" in kv and "CACHE_STORE" not in kv:
        warnings.append(
            f"Laravel {laravel_major} reads CACHE_STORE instead of legacy CACHE_DRIVER (found in {env_scan_path.name}). "
            "Review it manually; DockerLab does not modify custom app keys."
        )
    dbc = kv.get("DB_CONNECTION", "")
    if dbc in ("pgsql", "postgres", "postgresql"):
        suggested_db = "postgres"
        env_keys_hint.append("DB_CONNECTION=pgsql")
    elif dbc in ("mysql", "mariadb"):
        suggested_db = "mariadb"
        env_keys_hint.append(f"DB_CONNECTION={dbc}")
    elif dbc == "sqlite":
        notes.append("Source .env uses DB_CONNECTION=sqlite (DockerLab defaults to mariadb unless overridden).")
        env_keys_hint.append("DB_CONNECTION=sqlite")

    for rkey in ("CACHE_STORE", "CACHE_DRIVER", "SESSION_DRIVER", "QUEUE_CONNECTION"):
        val = kv.get(rkey, "")
        if "redis" in val:
            suggested_redis = True
            env_keys_hint.append(f"{rkey}={val}")
    qc = kv.get("QUEUE_CONNECTION", "")
    if qc and qc not in ("sync", "null"):
        notes.append(f"Non-sync QUEUE_CONNECTION ({qc}) detected; consider enabling `queue` and/or `scheduler` profiles.")

print(json.dumps({
    "stack": "laravel",
    "require_php": req_php,
    "require_extensions": req_exts,
    "suggested_db": suggested_db,
    "suggested_redis": suggested_redis,
    "suggested_profiles": sorted(set(profiles)),
    "env_present": env_path.is_file(),
    "env_keys_hint": env_keys_hint,
    "notes": notes,
    "warnings": warnings,
}))
PY
        ;;
    install_deps)
        PHP_VER="$(read_root_env PHP_VERSION 8.4)"
        echo "[laravel] Installing Composer dependencies in ${SRC_DIR} via dockerlab/php:${PHP_VER} ..."
        docker run --rm \
            --user "${HOST_UID}:${HOST_GID}" \
            -e COMPOSER_HOME=/tmp/.composer \
            -e HOME=/tmp \
            -v "${SRC_DIR}:/app" \
            -w /app \
            --entrypoint composer \
            "dockerlab/php:${PHP_VER}" \
            install --no-interaction --prefer-dist
        if [[ -f "${SRC_DIR}/package.json" ]]; then
            NODE_IMG="$(read_root_env NODE_IMAGE node:24.24.0-alpine)"
            echo "[laravel] Installing npm dependencies in ${SRC_DIR} via ${NODE_IMG} ..."
            docker run --rm \
                --user "${HOST_UID}:${HOST_GID}" \
                -e npm_config_cache=/tmp/.npm \
                -e HOME=/tmp \
                -v "${SRC_DIR}:/app" \
                -w /app \
                "${NODE_IMG}" \
                sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; npm install --no-audit --no-fund'
        fi
        ;;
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
            -v "${SRC_DIR}:/var/www/html" \
            -w /var/www/html \
            "${NODE_IMG}" npm run build
        ;;
    *)
        echo "[laravel] Unknown hook: ${HOOK}" >&2
        exit 1
        ;;
esac
