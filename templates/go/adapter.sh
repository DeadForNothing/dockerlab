#!/usr/bin/env bash
set -euo pipefail

# Go adapter hooks for DockerLab `dev` CLI.
# Keeps all Go-specific logic (cache volumes, go.mod starter, src/.env URL encoding) outside cli/core/.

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

ensure_cache_volumes() {
    local go_img
    go_img="$(read_root_env GO_IMAGE golang:1.27.5-alpine)"
    local mod_vol="dockerlab_go_mod_cache"
    local bld_vol="dockerlab_go_build_cache"
    local created_any=0

    for vol in "${mod_vol}" "${bld_vol}"; do
        if ! docker volume inspect "${vol}" >/dev/null 2>&1; then
            docker volume create --label com.dockerlab.managed=true --label com.dockerlab.component=go-cache "${vol}" >/dev/null
            created_any=1
        fi
    done

    # Docker initializes new named volumes as root:root; fix ownership once for non-root UID:GID.
    if [[ "${created_any}" -eq 1 ]]; then
        docker run --rm --user 0:0 \
            -v "${mod_vol}:/go-cache/pkg/mod" \
            -v "${bld_vol}:/go-cache/build" \
            "${go_img}" \
            chown -R "${HOST_UID}:${HOST_GID}" /go-cache/pkg/mod /go-cache/build
        echo "[go] Initialized shared Go cache volumes owned by ${HOST_UID}:${HOST_GID}."
    fi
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
    db_url = f"mysql://{quote(db_user, safe='')}:{quote(db_pass, safe='')}@{db_host}:{db_port}/{quote(db_name, safe='')}?charset=utf8mb4" if db_name else ""

rd_host = r.get("REDIS_HOST", "")
rd_port = r.get("REDIS_PORT", "")
rd_pass = r.get("REDIS_PASSWORD", "")
rd_db   = r.get("REDIS_DATABASE", "")
rd_pref = r.get("REDIS_PREFIX", "")

rd_auth = f":{quote(rd_pass, safe='')}@" if rd_pass else ""
rd_url = f"redis://{rd_auth}{rd_host}:{rd_port or '6379'}/{rd_db or '0'}" if rd_host else ""

updates = {
    "PORT": r.get("APP_INTERNAL_PORT", "8080"),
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
    echo "[go] Synchronized infra keys + URL-encoded DATABASE_URL/REDIS_URL into src/.env (APP_SECRET & custom keys preserved, mode 0600)."
}

case "${HOOK}" in
    inspect)
        python3 - "${SRC_DIR}" <<'PY'
import json, re, sys
from pathlib import Path
src = Path(sys.argv[1])
notes = []
gm = src / "go.mod"
if gm.is_file():
    text = gm.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"(?m)^module\s+(\S+)", text)
    if m:
        notes.append(f"Go module: {m.group(1)}")
    gv = re.search(r"(?m)^go\s+(\S+)", text)
    if gv:
        notes.append(f"go.mod version: {gv.group(1)}")
print(json.dumps({
    "stack": "go",
    "suggested_db": "mariadb",
    "suggested_redis": False,
    "suggested_profiles": ["worker"] if (src / "cmd" / "worker" / "main.go").is_file() else [],
    "env_present": (src / ".env").is_file(),
    "notes": notes,
    "warnings": [],
}))
PY
        ;;
    post_create)
        mkdir -p "${PROJ}/src"
        chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
        ensure_cache_volumes
        if [[ "${MODE}" == "fresh" ]]; then
            cat > "${PROJ}/src/go.mod" <<'GOMOD'
module dockerlab-go-app

go 1.27
GOMOD
            cat > "${PROJ}/src/main.go" <<'GO'
package main

import (
	"bufio"
	"encoding/json"
	"log"
	"net/http"
	"os"
	"strings"
)

func loadDotEnv(path string) {
	f, err := os.Open(path)
	if err != nil {
		return
	}
	defer f.Close()
	sc := bufio.NewScanner(f)
	for sc.Scan() {
		line := strings.TrimSpace(sc.Text())
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		k, v, ok := strings.Cut(line, "=")
		if !ok {
			continue
		}
		k = strings.TrimSpace(k)
		if _, exists := os.LookupEnv(k); !exists {
			_ = os.Setenv(k, strings.TrimSpace(v))
		}
	}
}

func main() {
	loadDotEnv(".env")
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		_ = json.NewEncoder(w).Encode(map[string]string{"status": "ok"})
	})
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		_ = json.NewEncoder(w).Encode(map[string]string{
			"message":      "سلام گو داکرلب! سرویس Go آماده است 🚀",
			"redis_prefix": os.Getenv("REDIS_PREFIX"),
			"port":         port,
		})
	})

	addr := "0.0.0.0:" + port
	log.Printf("[go] Listening on %s", addr)
	log.Fatal(http.ListenAndServe(addr, mux))
}
GO
            mkdir -p "${PROJ}/src/cmd/worker"
            cat > "${PROJ}/src/cmd/worker/main.go" <<'GO'
package main

import (
	"log"
	"os"
	"time"
)

func main() {
	log.Printf("[go-worker] Started (REDIS_PREFIX=%s). Replace this loop with your queue consumer.", os.Getenv("REDIS_PREFIX"))
	for {
		time.Sleep(30 * time.Second)
	}
}
GO
            chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
            sync_src_env
            echo "[go] Fresh zero-dep Go starter ready (owner ${HOST_UID}:${HOST_GID})."
        else
            echo "[go] Empty src/ prepared (owner ${HOST_UID}:${HOST_GID}). Clone your repo into src/ and run: dev sync ${DL_PROJECT_NAME:-<name>}"
        fi
        ;;
    sync_env)
        ensure_cache_volumes
        sync_src_env
        ;;
    post_start)
        if [[ -n "${DL_APP_PORT:-}" ]]; then
            echo "[go] App URL: http://127.0.0.1:${DL_APP_PORT} (health: /healthz)"
        fi
        echo "[go] Useful hooks: dev run ${DL_PROJECT_NAME:-<name>} tidy | build | test | shell"
        ;;
    tidy)
        ensure_cache_volumes
        # Unset host 127.0.0.1 proxy vars so Docker Desktop routes outbound HTTPS transparently.
        compose_cmd exec -T app sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; go mod tidy'
        ;;
    build)
        ensure_cache_volumes
        compose_cmd exec -T app sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; go build ./...'
        ;;
    test)
        ensure_cache_volumes
        compose_cmd exec -T app sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; go test ./...'
        ;;
    shell)
        compose_cmd exec app sh
        ;;
    *)
        echo "[go] Unknown hook: ${HOOK}" >&2
        exit 1
        ;;
esac
