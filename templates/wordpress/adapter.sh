#!/usr/bin/env bash
set -euo pipefail

# WordPress adapter hooks for DockerLab `dev` CLI.
# Keeps all WordPress-specific logic outside cli/core/.

HOOK="${1:-}"
PROJ="${DL_PROJECT_PATH:-$(pwd)}"
MODE="${DL_CREATE_MODE:-fresh}"
HOST_UID="${DL_HOST_UID:-$(id -u)}"
HOST_GID="${DL_HOST_GID:-$(id -g)}"

case "${HOOK}" in
    post_create)
        mkdir -p "${PROJ}/src/wp-content/uploads"
        if [[ "${MODE}" == "fresh" ]]; then
            APP_VER="${DL_APP_VERSION:-}"
            if [[ -n "${APP_VER}" ]]; then
                WP_URL="https://wordpress.org/wordpress-${APP_VER}.tar.gz"
                echo "[wordpress] Downloading WordPress ${APP_VER} into ${PROJ}/src ..."
            else
                WP_URL="https://wordpress.org/latest.tar.gz"
                echo "[wordpress] Downloading latest stable WordPress into ${PROJ}/src ..."
            fi
            TMP_TAR="$(mktemp /tmp/dl-wp-XXXXXX.tar.gz)"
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
