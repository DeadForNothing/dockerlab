#!/usr/bin/env bash
set -euo pipefail

# Node.js adapter hooks for DockerLab `dev` CLI.
# Keeps all Node-specific logic (npm, node --watch ESM starter, src/.env URL encoding) outside cli/core/.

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
    local app_env="${PROJ}/src/.env"
    if [[ ! -f "${app_env}" ]]; then
        mkdir -p "${PROJ}/src"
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
    db_url = f"mysql://{quote(db_user, safe='')}:{quote(db_pass, safe='')}@{db_host}:{db_port}/{quote(db_name, safe='')}?charset=utf8mb4" if db_name else ""

rd_host = r.get("REDIS_HOST", "")
rd_port = r.get("REDIS_PORT", "")
rd_pass = r.get("REDIS_PASSWORD", "")
rd_db   = r.get("REDIS_DATABASE", "")
rd_pref = r.get("REDIS_PREFIX", "")

rd_auth = f":{quote(rd_pass, safe='')}@" if rd_pass else ""
rd_url = f"redis://{rd_auth}{rd_host}:{rd_port or '6379'}/{rd_db or '0'}" if rd_host else ""

updates = {
    "PORT": r.get("APP_INTERNAL_PORT", "3000"),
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
    echo "[node] Synchronized infra keys + URL-encoded DATABASE_URL/REDIS_URL into src/.env (APP_SECRET & custom keys preserved, mode 0600)."
}

run_npm_install() {
    local node_img
    node_img="$(read_root_env NODE_IMAGE node:24.24.0-alpine)"
    # Unset host 127.0.0.1 proxy vars so Docker Desktop routes outbound HTTPS transparently.
    docker run --rm \
        --user "${HOST_UID}:${HOST_GID}" \
        -e HOME=/tmp \
        -e npm_config_cache=/tmp/.npm \
        -v "${PROJ}/src:/app" \
        -w /app \
        "${node_img}" \
        sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; npm install --no-audit --no-fund'
}

case "${HOOK}" in
    post_create)
        mkdir -p "${PROJ}/src"
        chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
        if [[ "${MODE}" == "fresh" ]]; then
            cat > "${PROJ}/src/package.json" <<'JSON'
{
  "name": "dockerlab-node-app",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "node --watch --env-file-if-exists=.env server.mjs",
    "start": "node --env-file-if-exists=.env server.mjs",
    "build": "echo 'No build step configured.'",
    "test": "node --test"
  },
  "dependencies": {
    "mysql2": "^3.14.0",
    "redis": "^5.0.0"
  }
}
JSON
            cat > "${PROJ}/src/server.mjs" <<'JS'
import http from 'node:http';

const port = Number(process.env.PORT || 3000);

const server = http.createServer((req, res) => {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  if (req.url === '/healthz') {
    res.writeHead(200);
    res.end(JSON.stringify({ status: 'ok' }));
    return;
  }
  res.writeHead(200);
  res.end(JSON.stringify({
    message: 'سلام نود داکرلب! سرویس Node 24 آماده است 🚀',
    redis_prefix: process.env.REDIS_PREFIX || '',
    port,
  }));
});

server.listen(port, '0.0.0.0', () => {
  console.log(`[node] Listening on 0.0.0.0:${port}`);
});
JS
            cat > "${PROJ}/src/worker.mjs" <<'JS'
import mysql from 'mysql2/promise';
import { createClient } from 'redis';

const prefix = process.env.REDIS_PREFIX || 'node_app:';
const queueKey = `${prefix}jobs`;

const dbPool = mysql.createPool({
  uri: process.env.DATABASE_URL,
  waitForConnections: true,
  connectionLimit: 4,
});

const redis = createClient({ url: process.env.REDIS_URL });
redis.on('error', (err) => console.error('[worker][redis]', err));

await redis.connect();
console.log(`[worker] Listening on Redis queue: ${queueKey}`);

while (true) {
  const item = await redis.blPop(queueKey, 5);
  if (!item) continue;
  const payload = item.element;
  await dbPool.execute(
    'CREATE TABLE IF NOT EXISTS dl_jobs (id INT AUTO_INCREMENT PRIMARY KEY, payload VARCHAR(255) NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci'
  );
  await dbPool.execute('INSERT INTO dl_jobs (payload) VALUES (?)', [payload]);
  console.log(`[worker] Processed job: ${payload}`);
}
JS
            chown "${HOST_UID}:${HOST_GID}" "${PROJ}/src/package.json" "${PROJ}/src/server.mjs" "${PROJ}/src/worker.mjs"
            echo "[node] Installing dependencies (mysql2, redis) via node:24.24.0-alpine ..."
            run_npm_install
            sync_src_env
            echo "[node] Fresh Node 24 ESM starter ready (owner ${HOST_UID}:${HOST_GID})."
        else
            echo "[node] Empty src/ prepared (owner ${HOST_UID}:${HOST_GID}). Clone your repo into src/ and run: dev sync ${DL_PROJECT_NAME:-<name>}"
        fi
        ;;
    sync_env)
        sync_src_env
        ;;
    post_start)
        if [[ -n "${DL_APP_PORT:-}" ]]; then
            echo "[node] App URL: http://127.0.0.1:${DL_APP_PORT} (health: /healthz)"
        fi
        echo "[node] Useful hooks: dev run ${DL_PROJECT_NAME:-<name>} install | build | test | shell"
        ;;
    install)
        run_npm_install
        ;;
    build)
        compose_cmd exec -T app npm run build
        ;;
    test)
        compose_cmd exec -T app npm test
        ;;
    shell)
        compose_cmd exec app sh
        ;;
    *)
        echo "[node] Unknown hook: ${HOOK}" >&2
        exit 1
        ;;
esac
