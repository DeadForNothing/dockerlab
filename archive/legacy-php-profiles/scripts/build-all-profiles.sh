#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage: build-all-profiles.sh [OPTIONS] [php_version ...]

Builds all standard profiles (profiles/*.json) for all supported PHP versions
(or only the specified PHP versions).

Options:
  --force         Rebuild even if valid images already exist
  --no-cache      Pass --no-cache to docker build (implies --force)
  -h, --help      Show this help
EOF
}

EXTRA_FLAGS=()
SELECTED_VERSIONS=()

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --force|--no-cache)
            EXTRA_FLAGS+=("$1")
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        -*)
            log_error "Unknown option: $1"
            usage >&2
            exit 1
            ;;
        *)
            SELECTED_VERSIONS+=("$1")
            shift
            ;;
    esac
done

require_runtime

if [[ "${#SELECTED_VERSIONS[@]}" -eq 0 ]]; then
    mapfile -t SELECTED_VERSIONS < <(get_supported_versions)
fi

mapfile -t PROFILES < <(get_standard_profiles)

log_info "Versions: ${SELECTED_VERSIONS[*]}"
log_info "Profiles: ${PROFILES[*]}"

for ver in "${SELECTED_VERSIONS[@]}"; do
    for profile in "${PROFILES[@]}"; do
        log_info "--- PHP ${ver} / profile '${profile}' ---"
        "${DOCKERLAB_SCRIPTS_DIR}/build-profile.sh" "${EXTRA_FLAGS[@]}" --php "${ver}" --profile "${profile}"
    done
done

log_ok "All standard profiles built/verified successfully."
