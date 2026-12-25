#!/usr/bin/env bash
set -euo pipefail

# WordPress adapter hooks for DockerLab `dev` CLI.
# Keeps all WordPress-specific logic outside cli/core/.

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

case "${HOOK}" in
    inspect)
        python3 - "${SRC_DIR}" <<'PY'
import json, re, sys
from pathlib import Path
src = Path(sys.argv[1])
wp_ver = None
ver_file = src / "wp-includes" / "version.php"
if ver_file.is_file():
    m = re.search(r"\$wp_version\s*=\s*'([^']+)'", ver_file.read_text(encoding="utf-8", errors="ignore"))
    if m:
        wp_ver = m.group(1)
has_cfg = (src / "wp-config.php").is_file()
has_content = (src / "wp-content").is_dir()
notes = []
warnings = []
if wp_ver:
    notes.append(f"Detected WordPress version: {wp_ver}")
if has_cfg:
    warnings.append("wp-config.php exists inside source; verify DockerLab's external wp-config.docker.php does not conflict.")
if has_content:
    notes.append("Found wp-content/ directory.")
print(json.dumps({
    "stack": "wordpress",
    "app_version": wp_ver,
    "suggested_db": "mariadb",
    "suggested_redis": (src / "wp-content" / "object-cache.php").is_file(),
    "suggested_profiles": [],
    "env_present": (src / ".env").is_file(),
    "notes": notes,
    "warnings": warnings,
}))
PY
        ;;
    post_create)
        mkdir -p "${SRC_DIR}/wp-content/uploads"
        if [[ "${MODE}" == "fresh" ]]; then
            APP_VER="${DL_APP_VERSION:-}"
            if [[ -n "${APP_VER}" ]]; then
                WP_URL="https://wordpress.org/wordpress-${APP_VER}.tar.gz"
                echo "[wordpress] Downloading WordPress ${APP_VER} into ${PROJ}/src ..."
            else
                WP_URL="https://wordpress.org/latest.tar.gz"
                echo "[wordpress] Downloading latest stable WordPress into ${PROJ}/src ..."
            fi
            TMP_TAR="$(mktemp /tmp/dlab-wp-XXXXXX.tar.gz)"
            trap 'rm -f "${TMP_TAR}"' EXIT
            if ! curl -fsSL "${WP_URL}" -o "${TMP_TAR}"; then
                echo "[ERROR] Failed to download WordPress from ${WP_URL} (version not found or network error)." >&2
                exit 1
            fi
            tar -xzf "${TMP_TAR}" -C "${PROJ}/src" --strip-components=1
            chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
            echo "[wordpress] Source ready (owner ${HOST_UID}:${HOST_GID}${APP_VER:+, version ${APP_VER}})."
        else
            chown -R "${HOST_UID}:${HOST_GID}" "${PROJ}/src"
            echo "[wordpress] Empty src/ prepared (owner ${HOST_UID}:${HOST_GID})."
        fi
        ;;
    post_start)
        if [[ -n "${DL_APP_PORT:-}" ]]; then
            echo "[wordpress] Site URL: http://127.0.0.1:${DL_APP_PORT}"
        fi
        echo "[wordpress] Tip: After installing/activating WooCommerce, save Settings -> Permalinks once."
        echo "[wordpress] Run WP-Cron manually via: dev run ${DL_PROJECT_NAME:-<name>} cron"
        ;;
    cron)
        PROFILE="$(grep -E '^COMPOSE_PROFILES=' "${PROJ}/.env" | tail -n 1 | cut -d= -f2- || true)"
        if [[ -n "${PROFILE}" ]]; then
            docker compose -f "${PROJ}/compose.yml" --env-file "${PROJ}/.env" --profile "${PROFILE}" exec -T php php /var/www/html/wp-cron.php
        else
            docker compose -f "${PROJ}/compose.yml" --env-file "${PROJ}/.env" exec -T php php /var/www/html/wp-cron.php
        fi
        echo "[wordpress] wp-cron.php executed."
        ;;
    *)
        echo "[wordpress] Unknown hook: ${HOOK}" >&2
        exit 1
        ;;
esac
