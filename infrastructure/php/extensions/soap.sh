#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${EXTENSIONS_DIR:-${SCRIPT_DIR}}/_helpers.sh"

RUNTIME_DEPS=(
    libxml2
)
BUILD_DEPS=(
    libxml2-dev
)

log_info "Installing SOAP extension from PHP source for PHP ${PHP_MAJOR_MINOR:-unknown}..."

apt_update_once
apt_install_runtime "${RUNTIME_DEPS[@]}"
ADDED_BUILD_DEPS="$(apt_install_build_track "${BUILD_DEPS[@]}")"

cleanup_build_deps() {
    apt_purge_build "${ADDED_BUILD_DEPS:-}"
}
trap cleanup_build_deps EXIT

docker-php-ext-install -j1 soap >&2

cleanup_build_deps
trap - EXIT

php -r '
    if (!extension_loaded("soap") || !class_exists("SoapClient")) {
        fwrite(STDERR, "SOAP functional check failed after cleanup\n");
        exit(1);
    }
'

log_info "SOAP extension installed and verified after cleanup."
