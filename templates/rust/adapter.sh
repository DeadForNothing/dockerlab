#!/usr/bin/env bash
set -euo pipefail

# Rust adapter hooks for DockerLab `dev` CLI.
# Keeps all Rust-specific logic (cargo cache volume, Cargo.toml starter, src/.env URL encoding, clean-target) outside cli/core/.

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

ensure_cache_volume() {
    local rust_img
    rust_img="$(read_root_env RUST_IMAGE rust:1.100.1-bookworm)"
    local cache_vol="dockerlab_cargo_cache"
    if ! docker volume inspect "${cache_vol}" >/dev/null 2>&1; then
        docker volume create --label com.dockerlab.managed=true --label com.dockerlab.component=rust-cache "${cache_vol}" >/dev/null
        # Docker initializes new named volumes as root:root; fix ownership once for non-root UID:GID.
        docker run --rm --user 0:0 \
            -v "${cache_vol}:/cargo-cache" \
            "${rust_img}" \
            chown -R "${HOST_UID}:${HOST_GID}" /cargo-cache
        echo "[rust] Initialized shared cargo cache volume '${cache_vol}' owned by ${HOST_UID}:${HOST_GID}."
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
    "PORT": r.get("APP_INTERNAL_PORT", "8084"),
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
    echo "[rust] Synchronized infra keys + URL-encoded DATABASE_URL/REDIS_URL into src/.env (APP_SECRET & custom keys preserved, mode 0600)."
}

case "${HOOK}" in
    inspect)
        python3 - "${SRC_DIR}" <<'PY'
import json, re, sys
from pathlib import Path
src = Path(sys.argv[1])
notes = []
ct = src / "Cargo.toml"
if ct.is_file():
    text = ct.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'(?m)^name\s*=\s*"([^"]+)"', text)
    if m:
        notes.append(f"Cargo package: {m.group(1)}")
    ed = re.search(r'(?m)^edition\s*=\s*"([^"]+)"', text)
    if ed:
        notes.append(f"Rust edition: {ed.group(1)}")
print(json.dumps({
    "stack": "rust",
    "suggested_db": "mariadb",
    "suggested_redis": False,
    "suggested_profiles": [],
    "env_present": (src / ".env").is_file(),
    "notes": notes,
    "warnings": [],
}))
PY
        ;;
    post_create)
        mkdir -p "${PROJ}/src"
        chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
        ensure_cache_volume
        if [[ "${MODE}" == "fresh" ]]; then
            mkdir -p "${PROJ}/src/src"
            cat > "${PROJ}/src/Cargo.toml" <<'TOML'
[package]
name = "dockerlab-rust-app"
version = "0.1.0"
edition = "2021"

# Zero heavy dependencies by default for instant compilation.
# Add axum / tokio / sqlx / redis as needed when building a real project.
[dependencies]
TOML
            cat > "${PROJ}/src/src/main.rs" <<'RS'
use std::env;
use std::fs;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};

fn load_dotenv(path: &str) {
    if let Ok(content) = fs::read_to_string(path) {
        for raw in content.lines() {
            let line = raw.trim();
            if line.is_empty() || line.starts_with('#') {
                continue;
            }
            if let Some((k, v)) = line.split_once('=') {
                let key = k.trim();
                if env::var_os(key).is_none() {
                    env::set_var(key, v.trim());
                }
            }
        }
    }
}

fn handle(mut stream: TcpStream, port: &str, redis_prefix: &str) {
    let mut buf = [0u8; 2048];
    let n = match stream.read(&mut buf) {
        Ok(n) if n > 0 => n,
        _ => return,
    };
    let req = String::from_utf8_lossy(&buf[..n]);
    let first_line = req.lines().next().unwrap_or("");
    let path = first_line.split_whitespace().nth(1).unwrap_or("/");

    let body = if path == "/healthz" {
        r#"{"status":"ok"}"#.to_string()
    } else {
        format!(
            r#"{{"message":"سلام راست داکرلب! سرویس Rust آماده است","redis_prefix":"{}","port":"{}"}}"#,
            redis_prefix, port
        )
    };

    let response = format!(
        "HTTP/1.1 200 OK\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
        body.len(),
        body
    );
    let _ = stream.write_all(response.as_bytes());
}

fn main() {
    load_dotenv(".env");
    let port = env::var("PORT").unwrap_or_else(|_| "8084".to_string());
    let redis_prefix = env::var("REDIS_PREFIX").unwrap_or_default();
    let addr = format!("0.0.0.0:{}", port);
    let listener = TcpListener::bind(&addr).expect("failed to bind TCP listener");
    println!("[rust] Listening on {}", addr);

    for stream in listener.incoming().flatten() {
        handle(stream, &port, &redis_prefix);
    }
}
RS
            chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
            sync_src_env
            echo "[rust] Fresh zero-dep Rust starter ready (owner ${HOST_UID}:${HOST_GID})."
        else
            echo "[rust] Empty src/ prepared (owner ${HOST_UID}:${HOST_GID}). Clone your repo into src/ and run: dev sync ${DL_PROJECT_NAME:-<name>}"
        fi
        ;;
    sync_env)
        ensure_cache_volume
        sync_src_env
        ;;
    post_start)
        if [[ -n "${DL_APP_PORT:-}" ]]; then
            echo "[rust] App URL: http://127.0.0.1:${DL_APP_PORT} (health: /healthz)"
        fi
        echo "[rust] Useful hooks: dev run ${DL_PROJECT_NAME:-<name>} check | build | test | clean-target | shell"
        ;;
    check)
        ensure_cache_volume
        # Unset host 127.0.0.1 proxy vars so Docker Desktop routes outbound HTTPS transparently.
        compose_cmd exec -T app sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; cargo check'
        ;;
    build)
        ensure_cache_volume
        compose_cmd exec -T app sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; cargo build'
        ;;
    test)
        ensure_cache_volume
        compose_cmd exec -T app sh -c 'unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; cargo test'
        ;;
    clean-target)
        local_target="${SRC_DIR}/target"
        if [[ -d "${local_target}" ]]; then
            # Extra safety guard: only ever remove <source_dir>/target.
            resolved="$(realpath "${local_target}")"
            src_resolved="$(realpath "${SRC_DIR}")"
            if [[ "${resolved}" == "${src_resolved}/target" ]]; then
                size_before="$(du -sh "${resolved}" | awk '{print $1}')"
                rm -rf "${resolved}"
                echo "[rust] Removed ${resolved} (reclaimed ${size_before})."
            else
                echo "[ERROR] Refusing to remove unexpected path: ${resolved}" >&2
                exit 1
            fi
        else
            echo "[rust] No target directory found under ${SRC_DIR} (nothing to clean)."
        fi
        ;;
    shell)
        compose_cmd exec app sh
        ;;
    *)
        echo "[rust] Unknown hook: ${HOOK}" >&2
        exit 1
        ;;
esac
