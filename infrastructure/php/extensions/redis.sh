#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${EXTENSIONS_DIR:-${SCRIPT_DIR}}/_helpers.sh"

EXT_VERSION="${EXT_VERSION:-6.4.0}"

log_info "Installing PhpRedis ${EXT_VERSION} for PHP ${PHP_MAJOR_MINOR:-unknown}..."
pecl_install_with_retry "redis-${EXT_VERSION}" 3
docker-php-ext-enable redis

php --ri redis >/dev/null
log_info "PhpRedis ${EXT_VERSION} installed."
