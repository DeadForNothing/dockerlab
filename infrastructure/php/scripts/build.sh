#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage: build.sh [OPTIONS] [php_version ...]

Builds DockerLab canonical shared PHP images (dockerlab/php:8.3, 8.4, 8.5)
from ONE unified Dockerfile (Dockerfile) and the central manifests.

- Installs all core extensions (conditionally skipping built-in modules)
  plus all supported optional/development extensions from manifests/extensions.json.
- Stores the SHA-256 build fingerprint ONLY in `com.dockerlab.manifest.hash`
  (creates NO `p-HASH` tags).
- Stops immediately if any version or extension fails (never silently skips).

Options:
  --force         Rebuild even if existing canonical tag has matching hash
  --no-cache      Pass --no-cache to docker build (implies --force)
  --plain         Force --progress=plain output
  --keep-prev     Tag an existing dockerlab/php:<ver> as dockerlab/php:<ver>-prev before overwrite
  -h, --help      Show this help
EOF
}

FORCE=0
NO_CACHE=0
PLAIN=0
KEEP_PREV=0
SELECTED=()

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --force) FORCE=1; shift ;;
        --no-cache) NO_CACHE=1; FORCE=1; shift ;;
        --plain) PLAIN=1; shift ;;
        --keep-prev) KEEP_PREV=1; shift ;;
        -h|--help) usage; exit 0 ;;
        -*)
            log_error "Unknown option: $1"
            usage >&2
            exit 1
            ;;
        *)
            SELECTED+=("$1")
            shift
            ;;
    esac
done

require_runtime

if [[ "${#SELECTED[@]}" -eq 0 ]]; then
    # Default build order: 8.3 -> 8.4 -> 8.5
    SELECTED=(8.3 8.4 8.5)
fi

for ver in "${SELECTED[@]}"; do
    META_JSON="$(python3 - "${DOCKERLAB_PHP_ROOT}" "${ver}" <<'PY'
import hashlib, json, os, sys

root, ver = sys.argv[1], sys.argv[2]

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def load_json(p):
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

versions = load_json(os.path.join(root, "manifests", "versions.json"))
core = load_json(os.path.join(root, "manifests", "core.json"))
exts = load_json(os.path.join(root, "manifests", "extensions.json"))

if ver not in versions["versions"] or versions["versions"][ver].get("status") != "supported":
    sys.stderr.write(f"Unsupported PHP version: {ver}\n")
    sys.exit(1)

ext_reg = exts["extensions"]
compatible = []
incompatible = []
for name, meta in sorted(ext_reg.items()):
    if meta.get("status") != "supported":
        incompatible.append(f"{name} (status={meta.get('status')})")
        continue
    if ver not in meta.get("supported_php_versions", []):
        incompatible.append(f"{name} (unsupported on PHP {ver})")
        continue
    compatible.append(name)

if incompatible:
    sys.stderr.write(f"Incompatible/unsupported extensions for PHP {ver}: {', '.join(incompatible)}\n")
    sys.exit(1)

installer_hashes = {
    name: sha256_file(os.path.join(root, "extensions", ext_reg[name]["installer"]))
    for name in compatible
}

payload = {
    "schema_version": 2,
    "php_version": ver,
    "version_meta": versions["versions"][ver],
    "composer": versions["composer"],
    "core": core,
    "extensions": compatible,
    "extension_manifest": {k: ext_reg[k] for k in compatible},
    "installer_hashes": installer_hashes,
    "dockerfile": sha256_file(os.path.join(root, "Dockerfile")),
    "install_sh": sha256_file(os.path.join(root, "extensions", "install.sh")),
    "helpers_sh": sha256_file(os.path.join(root, "extensions", "_helpers.sh")),
    "php_ini": sha256_file(os.path.join(root, "config", "php.ini")),
    "dev_ini": sha256_file(os.path.join(root, "config", "development.ini")),
    "prod_ini": sha256_file(os.path.join(root, "config", "production.ini")),
}
raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
mhash = hashlib.sha256(raw).hexdigest()

print(json.dumps({
    "registry": versions["registry"],
    "composer_version": versions["composer"]["version"],
    "extensions_csv": ",".join(compatible),
    "manifest_hash": mhash,
    "tag": f"{versions['registry']}:{ver}",
    "prev_tag": f"{versions['registry']}:{ver}-prev",
}))
PY
)"

    TAG="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["tag"])' <<< "${META_JSON}")"
    PREV_TAG="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["prev_tag"])' <<< "${META_JSON}")"
    COMPOSER_VER="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["composer_version"])' <<< "${META_JSON}")"
    EXTS_CSV="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["extensions_csv"])' <<< "${META_JSON}")"
    MHASH="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["manifest_hash"])' <<< "${META_JSON}")"
    MHASH_SHORT="${MHASH:0:12}"

    if [[ "${FORCE}" -eq 0 ]] && docker_image_exists "${TAG}"; then
        ACT_MANAGED="$(docker_image_label "${TAG}" "com.dockerlab.managed")"
        ACT_ROLE="$(docker_image_label "${TAG}" "com.dockerlab.role")"
        ACT_HASH="$(docker_image_label "${TAG}" "com.dockerlab.manifest.hash")"
        if [[ "${ACT_MANAGED}" == "true" && "${ACT_ROLE}" == "canonical" && "${ACT_HASH}" == "${MHASH}" ]]; then
            log_ok "Reusing valid canonical image: ${TAG} (hash=${MHASH_SHORT})"
            continue
        fi
    fi

    if [[ "${KEEP_PREV}" -eq 1 ]] && docker_image_exists "${TAG}"; then
        log_info "Tagging existing ${TAG} -> ${PREV_TAG} for rollback safety..."
        docker tag "${TAG}" "${PREV_TAG}"
    fi

    log_info "=== Building ${TAG} (extensions=${EXTS_CSV}, hash=${MHASH_SHORT}) ==="

    BUILD_ARGS=(
        build
        -f "${DOCKERLAB_PHP_ROOT}/Dockerfile"
        -t "${TAG}"
        --build-arg "PHP_VERSION=${ver}"
        --build-arg "COMPOSER_VERSION=${COMPOSER_VER}"
        --build-arg "PHP_EXTENSIONS=${EXTS_CSV}"
        --build-arg "MANIFEST_HASH=${MHASH}"
        --build-arg "SCHEMA_VERSION=2"
    )
    if [[ "${NO_CACHE}" -eq 1 ]]; then
        BUILD_ARGS+=(--no-cache)
    fi
    if [[ "${PLAIN}" -eq 1 ]]; then
        BUILD_ARGS+=(--progress=plain)
    fi
    BUILD_ARGS+=("${DOCKERLAB_PHP_ROOT}")

    docker "${BUILD_ARGS[@]}"
    log_ok "Built canonical image: ${TAG} (hash=${MHASH_SHORT}, extensions=${EXTS_CSV})"
done
