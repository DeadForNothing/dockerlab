#!/usr/bin/env bash
set -euo pipefail

# Python adapter hooks for DockerLab `dev` CLI.
# Keeps all Python-specific logic (src/.venv, pip, src/.env URL encoding, FastAPI starter) outside cli/core/.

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

compose_cmd() {
    local prof
    prof="$(read_root_env COMPOSE_PROFILES '')"
    local args=(-f "${PROJ}/compose.yml" --env-file "${PROJ}/.env")
    if [[ -n "${prof}" ]]; then
        IFS=',' read -r -a parr <<< "${prof}"
        for p in "${parr[@]}"; do
            [[ -n "${p}" ]] && args+=(--profile "${p}")
        done
    fi
    docker compose "${args[@]}" "$@"
}

sync_src_env() {
    local app_env="${SRC_DIR}/.env"
    if [[ ! -f "${app_env}" ]]; then
        mkdir -p "${SRC_DIR}"
        touch "${app_env}"
        chmod 600 "${app_env}"
    fi

    # Update ONLY infra keys inside src/.env, with URL-encoded DATABASE_URL & REDIS_URL.
    # Preserves APP_SECRET (once set) and all custom user variables.
    python3 - "${PROJ}/.env" "${app_env}" <<'PY'
import os, sys
from urllib.parse import quote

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
a = read_kv(app_env_path)

db_engine = (r.get("DB_ENGINE") or ("postgres" if r.get("DB_PORT") == "5432" else "mariadb")).strip().lower()
db_name = r.get("DB_NAME", "")
db_user = r.get("DB_USER", "")
db_pass = r.get("DB_PASSWORD", "")
if db_engine == "postgres":
    db_host = r.get("DB_HOST", "postgres")
    db_port = r.get("DB_PORT", "5432")
    db_url = f"postgresql://{quote(db_user, safe='')}:{quote(db_pass, safe='')}@{db_host}:{db_port}/{quote(db_name, safe='')}" if db_name else ""
elif db_engine == "none":
    db_host = db_port = db_name = db_user = db_pass = db_url = ""
else:
    db_host = r.get("DB_HOST", "mariadb")
    db_port = r.get("DB_PORT", "3306")
    db_url = f"mysql+pymysql://{quote(db_user, safe='')}:{quote(db_pass, safe='')}@{db_host}:{db_port}/{quote(db_name, safe='')}?charset=utf8mb4" if db_name else ""

rd_host = r.get("REDIS_HOST", "")
rd_port = r.get("REDIS_PORT", "")
rd_pass = r.get("REDIS_PASSWORD", "")
rd_db   = r.get("REDIS_DATABASE", "")
rd_pref = r.get("REDIS_PREFIX", "")

rd_auth = f":{quote(rd_pass, safe='')}@" if rd_pass else ""
rd_url = f"redis://{rd_auth}{rd_host}:{rd_port or '6379'}/{rd_db or '0'}" if rd_host else ""

updates = {
    "APP_PORT": r.get("APP_PORT", "8000"),
    "DB_ENGINE": db_engine,
    "DB_HOST": db_host,
    "DB_PORT": db_port,
    "DB_DATABASE": db_name,
    "DB_USERNAME": db_user,
    "DB_PASSWORD": db_pass,
    "REDIS_HOST": rd_host,
    "REDIS_PORT": rd_port,
    "REDIS_PASSWORD": rd_pass,
    "REDIS_DB": rd_db,
    "REDIS_PREFIX": rd_pref,
    "DATABASE_URL": db_url,
    "REDIS_URL": rd_url,
}
# Preserve existing APP_SECRET in src/.env if already set; otherwise seed from root .env
if not a.get("APP_SECRET") and r.get("APP_SECRET"):
    updates["APP_SECRET"] = r["APP_SECRET"]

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
    echo "[python] Synchronized infra keys + URL-encoded DATABASE_URL/REDIS_URL into src/.env (APP_SECRET & custom keys preserved, mode 0600)."
}

run_pip_install() {
    local py_img
    py_img="$(read_root_env PYTHON_IMAGE python:3.13.18-slim-bookworm)"
    # Unset host 127.0.0.1 proxy vars so Docker Desktop routes outbound HTTPS transparently.
    docker run --rm \
        --user "${HOST_UID}:${HOST_GID}" \
        -e HOME=/tmp \
        -e PIP_CACHE_DIR=/tmp/.pip-cache \
        -e VIRTUAL_ENV=/app/.venv \
        -e PATH=/app/.venv/bin:/usr/local/bin:/usr/bin:/bin \
        -u "${HOST_UID}:${HOST_GID}" \
        -v "${SRC_DIR}:/app" \
        -w /app \
        "${py_img}" \
        sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; pip install --no-input -r /app/requirements.txt'
}

case "${HOOK}" in
    inspect)
        python3 - "${SRC_DIR}" <<'PY'
import json, sys
from pathlib import Path
src = Path(sys.argv[1])
notes = []
if (src / "pyproject.toml").is_file():
    notes.append("Found pyproject.toml.")
if (src / "requirements.txt").is_file():
    notes.append("Found requirements.txt.")
if (src / "manage.py").is_file():
    notes.append("Django project detected (manage.py); set APP_CMD in root .env if needed.")
print(json.dumps({
    "stack": "python",
    "suggested_db": "mariadb",
    "suggested_redis": False,
    "suggested_profiles": ["worker"] if (src / "worker.py").is_file() else [],
    "env_present": (src / ".env").is_file(),
    "notes": notes,
    "warnings": [],
}))
PY
        ;;
    post_create)
        mkdir -p "${PROJ}/src"
        chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
        PY_IMG="$(read_root_env PYTHON_IMAGE python:3.13.18-slim-bookworm)"
        if [[ "${MODE}" == "fresh" ]]; then
            cat > "${PROJ}/src/requirements.txt" <<'REQ'
fastapi>=0.115
uvicorn[standard]>=0.32
python-dotenv>=1.0
pymysql>=1.1
redis>=5.2
REQ
            cat > "${PROJ}/src/main.py" <<'PY'
import os
from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv()
app = FastAPI(title="DockerLab Python Service")


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/")
def root():
    return {
        "message": "سلام پایتون داکرلب! سرویس FastAPI آماده است 🚀",
        "redis_prefix": os.getenv("REDIS_PREFIX", ""),
        "port": os.getenv("APP_PORT", "8000"),
    }
PY
            cat > "${PROJ}/src/worker.py" <<'PY'
import os
import time
import pymysql
import redis
from dotenv import load_dotenv

load_dotenv()

PREFIX = os.getenv("REDIS_PREFIX", "python_app:")
QUEUE_KEY = f"{PREFIX}jobs"


def db_connect():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "mariadb"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USERNAME", ""),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_DATABASE", ""),
        charset="utf8mb4",
        autocommit=True,
    )


def main():
    r = redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0"), decode_responses=True)
    print(f"[worker] Listening on Redis queue: {QUEUE_KEY}", flush=True)
    while True:
        item = r.blpop(QUEUE_KEY, timeout=5)
        if not item:
            continue
        _, payload = item
        with db_connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS dl_jobs (id INT AUTO_INCREMENT PRIMARY KEY, payload VARCHAR(255) NOT NULL) "
                    "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"
                )
                cur.execute("INSERT INTO dl_jobs (payload) VALUES (%s)", (payload,))
        print(f"[worker] Processed job: {payload}", flush=True)
        time.sleep(0.05)


if __name__ == "__main__":
    main()
PY
            chown "${HOST_UID}:${HOST_GID}" "${PROJ}/src/requirements.txt" "${PROJ}/src/main.py" "${PROJ}/src/worker.py"
            echo "[python] Creating local venv in src/.venv using ${PY_IMG} ..."
            docker run --rm --user "${HOST_UID}:${HOST_GID}" -e HOME=/tmp -v "${PROJ}/src:/app" -w /app "${PY_IMG}" \
                python -m venv /app/.venv
            echo "[python] Installing requirements into src/.venv ..."
            run_pip_install
            sync_src_env
            echo "[python] Fresh FastAPI project & .venv ready (owner ${HOST_UID}:${HOST_GID})."
        else
            echo "[python] Empty src/ prepared (owner ${HOST_UID}:${HOST_GID}). Clone your repo into src/, create .venv if needed, and run: dev sync ${DL_PROJECT_NAME:-<name>}"
        fi
        ;;
    sync_env)
        sync_src_env
        ;;
    post_start)
        if [[ -n "${DL_APP_PORT:-}" ]]; then
            echo "[python] App URL: http://127.0.0.1:${DL_APP_PORT} (health: /healthz)"
        fi
        echo "[python] Useful hooks: dev run ${DL_PROJECT_NAME:-<name>} install | freeze | test | shell"
        ;;
    install)
        if [[ ! -d "${SRC_DIR}/.venv" ]]; then
            PY_IMG="$(read_root_env PYTHON_IMAGE python:3.13.18-slim-bookworm)"
            docker run --rm --user "${HOST_UID}:${HOST_GID}" -e HOME=/tmp -v "${SRC_DIR}:/app" -w /app "${PY_IMG}" python -m venv /app/.venv
        fi
        run_pip_install
        ;;
    freeze)
        compose_cmd exec -T app pip freeze
        ;;
    test)
        compose_cmd exec -T app sh -c 'if [ -x /app/.venv/bin/pytest ]; then pytest; else echo "[python] pytest not installed in src/.venv." >&2; exit 1; fi'
        ;;
    shell)
        compose_cmd exec app sh
        ;;
    *)
        echo "[python] Unknown hook: ${HOOK}" >&2
        exit 1
        ;;
esac
