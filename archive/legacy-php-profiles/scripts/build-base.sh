#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage: build-base.sh [OPTIONS] <php_version>

Builds (or reuses if up-to-date) a DockerLab PHP base image.

Options:
  --force         Rebuild even if a valid image already exists
  --no-cache      Pass --no-cache to docker build (implies --force)
  --print-image   Print only the resulting image tag to stdout
  -h, --help      Show this help

Examples:
  ./scripts/build-base.sh 8.3
  ./scripts/build-base.sh 8.4 --force
  ./scripts/build-base.sh 8.5
EOF
}

FORCE=0
NO_CACHE=0
PRINT_IMAGE=0
PHP_VERSION=""

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --force)
            FORCE=1
            shift
            ;;
        --no-cache)
            NO_CACHE=1
            FORCE=1
            shift
            ;;
        --print-image)
            PRINT_IMAGE=1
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
            if [[ -n "${PHP_VERSION}" ]]; then
                log_error "Unexpected extra argument: $1"
                usage >&2
                exit 1
            fi
            PHP_VERSION="$1"
            shift
            ;;
    esac
done

if [[ -z "${PHP_VERSION}" ]]; then
    log_error "PHP version is required."
    usage >&2
    exit 1
fi

require_runtime

SPEC_JSON="$(resolve_spec_json "${PHP_VERSION}" "base" "")"

BASE_TAG="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["base_tag"])' <<< "${SPEC_JSON}")"
BASE_HASH="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["base_manifest_hash"])' <<< "${SPEC_JSON}")"
BASE_HASH_SHORT="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["base_manifest_hash_short"])' <<< "${SPEC_JSON}")"
BASE_STATUS="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["base_status"])' <<< "${SPEC_JSON}")"
COMPOSER_VERSION="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["composer_version"])' <<< "${SPEC_JSON}")"
SCHEMA_VERSION="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["schema_version"])' <<< "${SPEC_JSON}")"

if [[ "${BASE_STATUS}" == "valid" && "${FORCE}" -eq 0 ]]; then
    log_ok "Reusing valid base image: ${BASE_TAG} (hash=${BASE_HASH_SHORT})"
    if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
        printf '%s\n' "${BASE_TAG}"
    else
        printf 'Image: %s\n' "${BASE_TAG}"
        printf 'Status: reused\n'
        printf 'Manifest Hash: %s\n' "${BASE_HASH_SHORT}"
    fi
    exit 0
fi

if [[ "${BASE_STATUS}" == "stale" ]]; then
    log_warn "Existing base image ${BASE_TAG} is stale (manifest changed). Rebuilding..."
elif [[ "${FORCE}" -eq 1 ]]; then
    log_info "Forcing rebuild of base image ${BASE_TAG}..."
else
    log_info "Building base image ${BASE_TAG} (hash=${BASE_HASH_SHORT})..."
fi

BUILD_ARGS=(
    build
    -f "${DOCKERLAB_PHP_ROOT}/Dockerfile"
    -t "${BASE_TAG}"
    --build-arg "PHP_VERSION=${PHP_VERSION}"
    --build-arg "COMPOSER_VERSION=${COMPOSER_VERSION}"
    --build-arg "BASE_MANIFEST_HASH=${BASE_HASH}"
    --build-arg "SCHEMA_VERSION=${SCHEMA_VERSION}"
)

if [[ "${NO_CACHE}" -eq 1 ]]; then
    BUILD_ARGS+=(--no-cache)
fi

if [[ -n "${DOCKER_BUILD_PROGRESS:-}" ]]; then
    BUILD_ARGS+=(--progress "${DOCKER_BUILD_PROGRESS}")
fi

BUILD_ARGS+=("${DOCKERLAB_PHP_ROOT}")

# Send build logs to stderr when --print-image is set so stdout stays pure.
if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
    docker "${BUILD_ARGS[@]}" >&2
else
    docker "${BUILD_ARGS[@]}"
fi

log_ok "Built base image: ${BASE_TAG} (hash=${BASE_HASH_SHORT})"

if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
    printf '%s\n' "${BASE_TAG}"
else
    printf 'Image: %s\n' "${BASE_TAG}"
    printf 'Status: built\n'
    printf 'Manifest Hash: %s\n' "${BASE_HASH_SHORT}"
fi
