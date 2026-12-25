#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage: build.sh [OPTIONS]

Builds (or reuses if up-to-date) the independent DockerLab Nginx image.

Options:
  --force         Rebuild even if a valid image with matching hash exists
  --no-cache      Pass --no-cache to docker build (implies --force)
  --print-image   Print only the resulting image tag to stdout
  -h, --help      Show this help
EOF
}

FORCE=0
NO_CACHE=0
PRINT_IMAGE=0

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
        *)
            log_error "Unknown option: $1"
            usage >&2
            exit 1
            ;;
    esac
done

require_runtime

if [[ ! -f "${DOCKERLAB_NGINX_ROOT}/Dockerfile" ]]; then
    log_error "Dockerfile not found at ${DOCKERLAB_NGINX_ROOT}/Dockerfile"
    exit 1
fi

if [[ ! -f "${NGINX_MANIFEST}" ]]; then
    log_error "Manifest not found at ${NGINX_MANIFEST}"
    exit 1
fi

IMAGE_NAME="$(manifest_field image.full_name)"
BASE_IMAGE="$(manifest_field base_image.name)"
NGINX_VERSION="$(manifest_field base_image.nginx_version)"
SCHEMA_VERSION="$(manifest_field schema_version)"
EXPECTED_HASH="$(nginx_manifest_hash)"
HASH_SHORT="${EXPECTED_HASH:0:12}"

if [[ "${FORCE}" -eq 0 ]] && docker_image_exists "${IMAGE_NAME}"; then
    ACTUAL_MANAGED="$(docker_image_label "${IMAGE_NAME}" "com.dockerlab.managed")"
    ACTUAL_COMP="$(docker_image_label "${IMAGE_NAME}" "com.dockerlab.component")"
    ACTUAL_HASH="$(docker_image_label "${IMAGE_NAME}" "com.dockerlab.manifest.hash")"
    if [[ "${ACTUAL_MANAGED}" == "true" && "${ACTUAL_COMP}" == "nginx" && "${ACTUAL_HASH}" == "${EXPECTED_HASH}" ]]; then
        log_ok "Reusing valid Nginx image: ${IMAGE_NAME} (hash=${HASH_SHORT})"
        if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
            printf '%s\n' "${IMAGE_NAME}"
        else
            printf 'Image: %s\nStatus: reused\nManifest Hash: %s\n' "${IMAGE_NAME}" "${HASH_SHORT}"
        fi
        exit 0
    fi
    log_warn "Existing ${IMAGE_NAME} is stale or unmanaged; rebuilding..."
fi

log_info "Building ${IMAGE_NAME} from ${BASE_IMAGE} (hash=${HASH_SHORT})..."

BUILD_ARGS=(
    build
    -f "${DOCKERLAB_NGINX_ROOT}/Dockerfile"
    -t "${IMAGE_NAME}"
    --build-arg "NGINX_BASE_IMAGE=${BASE_IMAGE}"
    --build-arg "NGINX_VERSION=${NGINX_VERSION}"
    --build-arg "MANIFEST_HASH=${EXPECTED_HASH}"
    --build-arg "SCHEMA_VERSION=${SCHEMA_VERSION}"
)

if [[ "${NO_CACHE}" -eq 1 ]]; then
    BUILD_ARGS+=(--no-cache)
fi

BUILD_ARGS+=("${DOCKERLAB_NGINX_ROOT}")

if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
    docker "${BUILD_ARGS[@]}" >&2
    printf '%s\n' "${IMAGE_NAME}"
else
    docker "${BUILD_ARGS[@]}"
    log_ok "Built Nginx image: ${IMAGE_NAME} (hash=${HASH_SHORT})"
    printf 'Image: %s\nStatus: built\nManifest Hash: %s\n' "${IMAGE_NAME}" "${HASH_SHORT}"
fi
