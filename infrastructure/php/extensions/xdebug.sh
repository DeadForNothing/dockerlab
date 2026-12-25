#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${EXTENSIONS_DIR:-${SCRIPT_DIR}}/_helpers.sh"

EXT_VERSION="${EXT_VERSION:-3.5.3}"

log_info "Installing Xdebug ${EXT_VERSION} for PHP ${PHP_MAJOR_MINOR:-unknown}..."
pecl_install_with_retry "xdebug-${EXT_VERSION}" 3
docker-php-ext-enable xdebug

# Safe default config: loaded as Zend extension, inactive until XDEBUG_MODE env
# or project ini override enables debugging/coverage/profiling.
cat > /usr/local/etc/php/conf.d/98-dockerlab-xdebug.ini <<'EOF'
; DockerLab - Xdebug default settings
; Override via XDEBUG_MODE env var (e.g., debug,develop) or custom ini mount.
xdebug.mode = off
xdebug.start_with_request = trigger
xdebug.client_host = host.docker.internal
xdebug.client_port = 9003
EOF

php --ri xdebug >/dev/null
log_info "Xdebug ${EXT_VERSION} installed with default mode=off."
