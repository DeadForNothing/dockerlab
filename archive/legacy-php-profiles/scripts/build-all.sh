#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage: build-all.sh [OPTIONS]

Builds all supported DockerLab PHP base images (from manifests/versions.json).

Options:
  --with-profiles   Also build all standard profiles after base images
  --force           Rebuild even if valid images already exist
  --no-cache        Pass --no-cache to docker build (implies --force)
  -h, --help        Show this help
EOF
}

WITH_PROFILES=0
EXTRA_FLAGS=()

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --with-profiles)
            WITH_PROFILES=1
            shift
            ;;
        --force|--no-cache)
            EXTRA_FLAGS+=("$1")
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            usage >&2
            exit 1
            ;;
    esac
done

require_runtime

mapfile -t VERSIONS < <(get_supported_versions)
if [[ "${#VERSIONS[@]}" -eq 0 ]]; then
    log_error "No supported PHP versions found in ${VERSIONS_MANIFEST}"
    exit 1
fi

log_info "Building base images for PHP versions: ${VERSIONS[*]}"
for ver in "${VERSIONS[@]}"; do
    log_info "--- Base PHP ${ver} ---"
    "${DOCKERLAB_SCRIPTS_DIR}/build-base.sh" "${EXTRA_FLAGS[@]}" "${ver}"
done

if [[ "${WITH_PROFILES}" -eq 1 ]]; then
    log_info "Building all standard profiles..."
    "${DOCKERLAB_SCRIPTS_DIR}/build-all-profiles.sh" "${EXTRA_FLAGS[@]}"
fi

log_ok "build-all completed successfully."
