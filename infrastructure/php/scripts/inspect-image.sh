#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage:
  inspect-image.sh <php_version> [ext1 ext2 ...]
  inspect-image.sh --php <php_version> --profile <name>
  inspect-image.sh --config <project.yaml>
  inspect-image.sh --image <docker_image_tag>

Inspects image metadata, DockerLab labels, manifest validity, PHP version,
installed modules, Composer version, and PHP-FPM configuration health.
EOF
}

DIRECT_IMAGE=""
PHP_VERSION=""
PROFILE_NAME=""
CONFIG_PATH=""
EXTENSIONS=()

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --image)
            [[ "$#" -lt 2 ]] && { log_error "--image requires a value"; exit 1; }
            DIRECT_IMAGE="$2"
            shift 2
            ;;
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
            if [[ -z "${PHP_VERSION}" && -z "${CONFIG_PATH}" && -z "${DIRECT_IMAGE}" && "$1" =~ ^[0-9]+\.[0-9]+$ ]]; then
                PHP_VERSION="$1"
            elif [[ -z "${DIRECT_IMAGE}" && -z "${PHP_VERSION}" && "$1" == *:* ]]; then
                DIRECT_IMAGE="$1"
            else
                EXTENSIONS+=("$1")
            fi
            shift
            ;;
    esac
done

require_runtime

EXPECTED_HASH=""
TARGET_IMAGE="${DIRECT_IMAGE}"
EXT_LIST=""

if [[ -z "${TARGET_IMAGE}" ]]; then
    SPEC_JSON="$(resolve_spec_json "${PHP_VERSION}" "${PROFILE_NAME}" "${CONFIG_PATH}" "${EXTENSIONS[@]}")"
    TARGET_IMAGE="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["canonical_tag"])' <<< "${SPEC_JSON}")"
    PRIMARY_TAG="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["primary_tag"])' <<< "${SPEC_JSON}")"
    EXPECTED_HASH="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["base_manifest_hash"] if d["role"]=="base" else d["profile_hash"])' <<< "${SPEC_JSON}")"
    STATUS="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["profile_status"])' <<< "${SPEC_JSON}")"
    EXT_LIST="$(python3 -c 'import json,sys; print(",".join(json.load(sys.stdin)["extensions"]))' <<< "${SPEC_JSON}")"

    printf '=== Resolution ===\n'
    printf 'Primary Tag:    %s\n' "${PRIMARY_TAG}"
    printf 'Canonical Tag:  %s\n' "${TARGET_IMAGE}"
    printf 'Cache Status:   %s\n' "${STATUS^^}"
    printf 'Expected Hash:  %s\n' "${EXPECTED_HASH:0:12}"
    printf '\n'

    if ! docker_image_exists "${TARGET_IMAGE}"; then
        log_warn "Image ${TARGET_IMAGE} is not built locally yet."
        exit 1
    fi
else
    if ! docker_image_exists "${TARGET_IMAGE}"; then
        log_error "Image not found locally: ${TARGET_IMAGE}"
        exit 1
    fi
    EXT_LIST="$(docker_image_label "${TARGET_IMAGE}" "org.dockerlab.extensions")"
fi

printf '=== Docker Image Metadata ===\n'
docker image inspect "${TARGET_IMAGE}" | python3 -c '
import json, sys
img = json.load(sys.stdin)[0]
size_mb = img.get("Size", 0) / (1024 * 1024)
repo_tags = ", ".join(img.get("RepoTags") or [])
img_id = img.get("Id", "")[:19]
created = img.get("Created", "")
cfg = img.get("Config") or {}
print(f"Image ID:       {img_id}")
print(f"Repo Tags:      {repo_tags}")
print(f"Size:           {size_mb:.1f} MB")
print(f"Created:        {created}")
entrypoint = cfg.get("Entrypoint")
default_cmd = cfg.get("Cmd")
print(f"Entrypoint:     {entrypoint}")
print(f"Default CMD:    {default_cmd}")
labels = cfg.get("Labels") or {}
print("DockerLab Labels:")
for k in sorted(labels):
    if k.startswith("org.dockerlab."):
        print(f"  {k} = {labels[k]}")
'

if [[ -n "${EXPECTED_HASH}" ]]; then
    ACTUAL_ROLE="$(docker_image_label "${TARGET_IMAGE}" "org.dockerlab.role")"
    if [[ "${ACTUAL_ROLE}" == "base" ]]; then
        ACTUAL_HASH="$(docker_image_label "${TARGET_IMAGE}" "org.dockerlab.manifest.hash")"
    else
        ACTUAL_HASH="$(docker_image_label "${TARGET_IMAGE}" "org.dockerlab.profile.hash")"
    fi
    if [[ "${ACTUAL_HASH}" == "${EXPECTED_HASH}" ]]; then
        printf 'Hash Check:     MATCH (%s)\n' "${EXPECTED_HASH:0:12}"
    else
        printf 'Hash Check:     MISMATCH (actual=%s expected=%s)\n' "${ACTUAL_HASH:0:12}" "${EXPECTED_HASH:0:12}"
    fi
fi

printf '\n=== Runtime Inspection (PHP CLI) ===\n'
docker run --rm --entrypoint php "${TARGET_IMAGE}" -v
printf '\n=== Composer ===\n'
docker run --rm --entrypoint composer "${TARGET_IMAGE}" --version 2>&1 || true

printf '\n=== PHP Modules ===\n'
docker run --rm --entrypoint php "${TARGET_IMAGE}" -m

if [[ -n "${EXT_LIST}" ]]; then
    printf '\n=== Optional Extension Details ===\n'
    for ext in ${EXT_LIST//,/ }; do
        printf -- '--- php --ri %s ---\n' "${ext}"
        docker run --rm --entrypoint php "${TARGET_IMAGE}" --ri "${ext}" | head -n 12
    done
fi

printf '\n=== PHP-FPM Config Test ===\n'
docker run --rm --entrypoint php-fpm "${TARGET_IMAGE}" -tt
