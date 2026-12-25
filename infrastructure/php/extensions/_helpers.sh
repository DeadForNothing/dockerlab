#!/usr/bin/env bash
set -euo pipefail

log_info() {
    printf '[ext] %s\n' "$*" >&2
}

log_error() {
    printf '[ext][ERROR] %s\n' "$*" >&2
}

APT_UPDATED=0

apt_update_once() {
    if [[ "${APT_UPDATED}" -eq 0 ]]; then
        log_info "Updating apt package index..."
        apt-get update >&2
        APT_UPDATED=1
    fi
}

is_pkg_installed() {
    local pkg="$1"
    dpkg-query -W -f='${Status}' "${pkg}" 2>/dev/null | grep -q "install ok installed"
}

apt_install_runtime() {
    if [[ "$#" -eq 0 ]]; then
        return 0
    fi
    apt_update_once
    apt-get install -y --no-install-recommends "$@" >&2
    apt-mark manual "$@" >/dev/null 2>&1
}

# Installs build packages (logging to stderr) and writes ONLY the packages
# that were NOT previously installed to stdout so the caller can safely purge them.
apt_install_build_track() {
    local to_purge=()
    if [[ "$#" -eq 0 ]]; then
        return 0
    fi
    apt_update_once
    for pkg in "$@"; do
        if ! is_pkg_installed "${pkg}"; then
            to_purge+=("${pkg}")
        fi
    done
    apt-get install -y --no-install-recommends "$@" >&2
    printf '%s\n' "${to_purge[*]:-}"
}

apt_purge_build() {
    local pkgs="${1:-}"
    if [[ -n "${pkgs}" ]]; then
        log_info "Purging build-only packages: ${pkgs}"
        # shellcheck disable=SC2086
        apt-get purge -y --auto-remove ${pkgs} >&2
    fi
}

# Run pecl install single-threaded with defaults for any interactive prompts
# (uses a temporary answers file to avoid SIGPIPE under `set -o pipefail`).
pecl_install_with_retry() {
    local package_spec="$1"
    local max_attempts="${2:-3}"
    local attempt=1
    local answers_file
    answers_file="$(mktemp)"
    printf '\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n' > "${answers_file}"

    while [[ "${attempt}" -le "${max_attempts}" ]]; do
        log_info "Installing PECL package '${package_spec}' (attempt ${attempt}/${max_attempts})..."
        if [[ "${attempt}" -gt 1 ]]; then
            pecl channel-update pecl.php.net >&2 || true
        fi
        if MAKEFLAGS="-j1" pecl install "${package_spec}" < "${answers_file}" >&2; then
            rm -f "${answers_file}"
            return 0
        fi
        log_error "PECL install failed for '${package_spec}' on attempt ${attempt}."
        attempt=$((attempt + 1))
        sleep 2
    done

    rm -f "${answers_file}"
    log_error "Exhausted ${max_attempts} attempts installing '${package_spec}'."
    return 1
}

verify_php_module() {
    local module_name="$1"
    local php_check="${2:-}"

    if ! php -m | grep -Fxiq "${module_name}"; then
        log_error "PHP module '${module_name}' is not loaded after installation."
        php -m >&2 || true
        return 1
    fi

    if [[ -n "${php_check}" ]]; then
        if ! php -r "${php_check}" >&2; then
            log_error "Runtime PHP verification failed for '${module_name}'."
            return 1
        fi
    fi

    log_info "Verified PHP module '${module_name}'."
}
