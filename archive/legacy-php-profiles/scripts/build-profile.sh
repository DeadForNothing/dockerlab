#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage:
  build-profile.sh [OPTIONS] <php_version> [ext1 ext2 ...]
  build-profile.sh [OPTIONS] --php <php_version> --profile <name> [ext1 ...]
  build-profile.sh [OPTIONS] --config <project.yaml>

Dynamically builds (or reuses) a deduplicated DockerLab PHP profile image.
Extension order does not matter; images are keyed by PHP version, base manifest
hash, sorted extension list, and installer/manifest hashes.

Options:
  --php <ver>         PHP version (e.g. 8.3, 8.4, 8.5)
  --profile <name>    Named profile from profiles/<name>.json (or "custom")
  --config <file>     Project YAML configuration file
  --force             Rebuild profile image even if a valid image exists
  --force-base        Force rebuild of the base image as well
  --no-cache          Pass --no-cache to docker build (implies --force)
  --print-image       Print only the resulting primary image tag to stdout
  -h, --help          Show this help

Examples:
  ./scripts/build-profile.sh 8.5 redis imagick
  ./scripts/build-profile.sh 8.5 imagick redis      # reuses exact same image
  ./scripts/build-profile.sh 8.3 --profile wordpress
  ./scripts/build-profile.sh 8.4                    # resolves to 8.4-base
  ./scripts/build-profile.sh --config examples/project-config.example.yaml
EOF
}

FORCE=0
FORCE_BASE=0
NO_CACHE=0
PRINT_IMAGE=0
PHP_VERSION=""
PROFILE_NAME=""
CONFIG_PATH=""
EXTENSIONS=()

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --php)
            [[ "$#" -lt 2 ]] && { log_error "--php requires a value"; exit 1; }
            PHP_VERSION="$2"
            shift 2
            ;;
        --profile)
            [[ "$#" -lt 2 ]] && { log_error "--profile requires a value"; exit 1; }
            PROFILE_NAME="$2"
            shift 2
            ;;
        --config)
            [[ "$#" -lt 2 ]] && { log_error "--config requires a value"; exit 1; }
            CONFIG_PATH="$2"
            shift 2
            ;;
        --force)
            FORCE=1
            shift
            ;;
        --force-base)
            FORCE_BASE=1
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
            if [[ -z "${PHP_VERSION}" && -z "${CONFIG_PATH}" && "$1" =~ ^[0-9]+\.[0-9]+$ ]]; then
                PHP_VERSION="$1"
            else
                EXTENSIONS+=("$1")
            fi
            shift
            ;;
    esac
done

require_runtime

# Support positional profile shorthand like `./scripts/build-profile.sh 8.3 full`
# when a single non-extension token matches a JSON file in profiles/.
if [[ -z "${PROFILE_NAME}" && -z "${CONFIG_PATH}" && "${#EXTENSIONS[@]}" -eq 1 ]]; then
    CAND="${EXTENSIONS[0]}"
    if [[ -f "${DOCKERLAB_PROFILES_DIR}/${CAND}.json" ]]; then
        PROFILE_NAME="${CAND}"
        EXTENSIONS=()
    fi
fi

# 1. Validate inputs, PHP version, extension compatibility, and compute hashes
SPEC_JSON="$(resolve_spec_json "${PHP_VERSION}" "${PROFILE_NAME}" "${CONFIG_PATH}" "${EXTENSIONS[@]}")"

read_field() {
    python3 -c "import json,sys; d=json.load(sys.stdin); v=d.get(sys.argv[1]); print('' if v is None else v)" "$1" <<< "${SPEC_JSON}"
}

RES_PHP="$(read_field php_version)"
RES_PROFILE_NAME="$(read_field profile_name)"
RES_BASE_TAG="$(read_field base_tag)"
RES_BASE_HASH="$(read_field base_manifest_hash)"
RES_BASE_STATUS="$(read_field base_status)"
RES_CANONICAL_TAG="$(read_field canonical_tag)"
RES_PRIMARY_TAG="$(read_field primary_tag)"
RES_PROFILE_HASH="$(read_field profile_hash)"
RES_PROFILE_HASH_SHORT="$(read_field profile_hash_short)"
RES_PROFILE_STATUS="$(read_field profile_status)"
RES_SCHEMA_VERSION="$(read_field schema_version)"
RES_MANIFEST_VERSION="$(read_field manifest_version)"
RES_EXTS_CSV="$(python3 -c 'import json,sys; print(",".join(json.load(sys.stdin)["extensions"]))' <<< "${SPEC_JSON}")"
RES_SKIPPED_CORE="$(python3 -c 'import json,sys; print(",".join(json.load(sys.stdin)["skipped_core_extensions"]))' <<< "${SPEC_JSON}")"
RES_INCOMPATIBLE="$(SPEC_JSON="${SPEC_JSON}" python3 - <<'PY'
import json, os
d = json.loads(os.environ["SPEC_JSON"])
print("; ".join(f"{i['name']} ({i['reason']})" for i in d.get("incompatible_extensions", [])))
PY
)"
mapfile -t RES_ALIAS_TAGS < <(python3 -c 'import json,sys; print("\n".join(json.load(sys.stdin)["alias_tags"]))' <<< "${SPEC_JSON}")

if [[ -n "${RES_SKIPPED_CORE}" ]]; then
    log_info "Note: core extension(s) already included in base image: ${RES_SKIPPED_CORE}"
fi

if [[ -n "${RES_INCOMPATIBLE}" ]]; then
    log_warn "Skipped incompatible/unsupported extension(s) from manifest: ${RES_INCOMPATIBLE}"
fi

# 2. Ensure base image exists and is valid (rebuild if missing, stale, or forced)
if [[ "${RES_BASE_STATUS}" != "valid" || "${FORCE_BASE}" -eq 1 ]]; then
    BASE_CMD=("${DOCKERLAB_SCRIPTS_DIR}/build-base.sh" "${RES_PHP}" --print-image)
    if [[ "${FORCE_BASE}" -eq 1 ]]; then
        BASE_CMD+=(--force)
    fi
    if [[ "${NO_CACHE}" -eq 1 ]]; then
        BASE_CMD+=(--no-cache)
    fi
    log_info "Ensuring base image ${RES_BASE_TAG} (current status: ${RES_BASE_STATUS})..."
    "${BASE_CMD[@]}" >/dev/null
    # Re-resolve now that base image is freshly built/valid
    SPEC_JSON="$(resolve_spec_json "${PHP_VERSION}" "${PROFILE_NAME}" "${CONFIG_PATH}" "${EXTENSIONS[@]}")"
    RES_BASE_HASH="$(read_field base_manifest_hash)"
    RES_PROFILE_HASH="$(read_field profile_hash)"
    RES_PROFILE_HASH_SHORT="$(read_field profile_hash_short)"
    RES_PROFILE_STATUS="$(read_field profile_status)"
    RES_CANONICAL_TAG="$(read_field canonical_tag)"
    RES_PRIMARY_TAG="$(read_field primary_tag)"
fi

ensure_alias_tags() {
    local target="$1"
    local tag
    for tag in "${RES_ALIAS_TAGS[@]}"; do
        [[ -z "${tag}" || "${tag}" == "${target}" ]] && continue
        docker tag "${target}" "${tag}"
    done
}

# 3. If no optional extensions requested, reuse base image directly
if [[ -z "${RES_EXTS_CSV}" ]]; then
    ensure_alias_tags "${RES_BASE_TAG}"
    log_ok "Resolved to base image: ${RES_BASE_TAG} (no optional extensions required)"
    if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
        printf '%s\n' "${RES_BASE_TAG}"
    else
        printf 'Image: %s\n' "${RES_BASE_TAG}"
        printf 'Canonical: %s\n' "${RES_BASE_TAG}"
        printf 'Extensions: (base core only)\n'
        printf 'Status: reused-base\n'
        printf 'Hash: %s\n' "${RES_BASE_HASH:0:12}"
    fi
    exit 0
fi

# 4. Check for stale friendly aliases (informs user when manifest/installer changed)
STALE_ALIASES="$(python3 -c '
import json, sys
d = json.load(sys.stdin)
stale = [t for t, m in d.get("alias_statuses", {}).items() if m.get("status") == "stale"]
print(" ".join(stale))
' <<< "${SPEC_JSON}")"

if [[ -n "${STALE_ALIASES}" ]]; then
    log_warn "Detected stale alias tag(s) (manifest/installer/base changed): ${STALE_ALIASES}"
fi

# 5. Reuse canonical image if valid and not forced
if [[ "${RES_PROFILE_STATUS}" == "valid" && "${FORCE}" -eq 0 ]]; then
    ensure_alias_tags "${RES_CANONICAL_TAG}"
    log_ok "Reusing existing valid profile image: ${RES_CANONICAL_TAG} (hash=${RES_PROFILE_HASH_SHORT}, extensions=${RES_EXTS_CSV})"
    if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
        printf '%s\n' "${RES_PRIMARY_TAG}"
    else
        printf 'Image: %s\n' "${RES_PRIMARY_TAG}"
        printf 'Canonical: %s\n' "${RES_CANONICAL_TAG}"
        printf 'Aliases: %s\n' "${RES_ALIAS_TAGS[*]:-none}"
        printf 'Extensions: %s\n' "${RES_EXTS_CSV}"
        printf 'Status: reused\n'
        printf 'Hash: %s\n' "${RES_PROFILE_HASH_SHORT}"
    fi
    exit 0
fi

# 6. Build new profile image from the version's base image
log_info "Building profile image ${RES_CANONICAL_TAG} (PHP ${RES_PHP}, extensions=${RES_EXTS_CSV}, hash=${RES_PROFILE_HASH_SHORT})..."

BUILD_ARGS=(
    build
    -f "${DOCKERLAB_PHP_ROOT}/Dockerfile.profile"
    -t "${RES_CANONICAL_TAG}"
    --build-arg "BASE_IMAGE=${RES_BASE_TAG}"
    --build-arg "PHP_VERSION=${RES_PHP}"
    --build-arg "PHP_EXTENSIONS=${RES_EXTS_CSV}"
    --build-arg "PROFILE_HASH=${RES_PROFILE_HASH}"
    --build-arg "BASE_MANIFEST_HASH=${RES_BASE_HASH}"
    --build-arg "MANIFEST_VERSION=${RES_MANIFEST_VERSION}"
    --build-arg "PROFILE_NAME=${RES_PROFILE_NAME:-custom}"
    --build-arg "SCHEMA_VERSION=${RES_SCHEMA_VERSION}"
)

if [[ "${NO_CACHE}" -eq 1 ]]; then
    BUILD_ARGS+=(--no-cache)
fi

if [[ -n "${DOCKER_BUILD_PROGRESS:-}" ]]; then
    BUILD_ARGS+=(--progress "${DOCKER_BUILD_PROGRESS}")
fi

BUILD_ARGS+=("${DOCKERLAB_PHP_ROOT}")

if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
    docker "${BUILD_ARGS[@]}" >&2
else
    docker "${BUILD_ARGS[@]}"
fi

ensure_alias_tags "${RES_CANONICAL_TAG}"

log_ok "Built profile image: ${RES_PRIMARY_TAG} -> ${RES_CANONICAL_TAG} (hash=${RES_PROFILE_HASH_SHORT})"

if [[ "${PRINT_IMAGE}" -eq 1 ]]; then
    printf '%s\n' "${RES_PRIMARY_TAG}"
else
    printf 'Image: %s\n' "${RES_PRIMARY_TAG}"
    printf 'Canonical: %s\n' "${RES_CANONICAL_TAG}"
    printf 'Aliases: %s\n' "${RES_ALIAS_TAGS[*]:-none}"
    printf 'Extensions: %s\n' "${RES_EXTS_CSV}"
    printf 'Status: built\n'
    printf 'Hash: %s\n' "${RES_PROFILE_HASH_SHORT}"
fi
