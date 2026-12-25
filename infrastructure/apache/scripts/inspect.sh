#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage: inspect.sh [OPTIONS]

Read-only inspection of the DockerLab Apache image, labels, manifest hash,
version, loaded modules, virtual hosts, compile settings, and containers.

Options:
  --verbose   Also show `httpd -V` compile settings
  -h, --help  Show this help
EOF
}

VERBOSE=0

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --verbose)
            VERBOSE=1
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

IMAGE_NAME="$(manifest_field image.full_name)"
EXPECTED_HASH="$(apache_manifest_hash)"

if ! docker_image_exists "${IMAGE_NAME}"; then
    log_error "Image not built locally yet: ${IMAGE_NAME}"
    exit 1
fi

printf '=== DockerLab Apache Image Metadata ===\n'
INSPECT_JSON="$(docker image inspect "${IMAGE_NAME}")"
INSPECT_JSON="${INSPECT_JSON}" EXPECTED_HASH="${EXPECTED_HASH}" python3 - <<'PY'
import json, os
img = json.loads(os.environ["INSPECT_JSON"])[0]
cfg = img.get("Config") or {}
labels = cfg.get("Labels") or {}
exp = os.environ["EXPECTED_HASH"]
act = labels.get("com.dockerlab.manifest.hash", "")
size_mb = img.get("Size", 0) / (1024 * 1024)
print(f"Image ID:       {img.get('Id', '')[:19]}")
print(f"Repo Tags:      {', '.join(img.get('RepoTags') or [])}")
print(f"Size:           {size_mb:.1f} MB")
print(f"Created:        {img.get('Created', '')}")
print(f"Stop Signal:    {cfg.get('StopSignal')}")
print(f"Healthcheck:    {(cfg.get('Healthcheck') or {}).get('Test')}")
print("DockerLab Labels:")
for k in sorted(labels):
    if k.startswith("com.dockerlab."):
        print(f"  {k} = {labels[k]}")
status = "MATCH" if act == exp else "MISMATCH (stale)"
print(f"Hash Check:     {status} (expected={exp[:12]}, actual={act[:12]})")
PY

printf '\n=== Apache Version & No-PHP Check ===\n'
docker run --rm --entrypoint sh "${IMAGE_NAME}" -c 'httpd -v; if command -v php >/dev/null 2>&1; then echo "ERROR: PHP found inside Apache image!"; exit 1; else echo "PHP inside Apache: NO (clean)"; fi'

printf '\n=== Configuration Syntax (httpd -t) ===\n'
docker run --rm --entrypoint httpd "${IMAGE_NAME}" -t

printf '\n=== Virtual Host Dump (httpd -S) ===\n'
docker run --rm --entrypoint httpd "${IMAGE_NAME}" -S

printf '\n=== Loaded Modules (httpd -M) ===\n'
docker run --rm --entrypoint httpd "${IMAGE_NAME}" -M

if [[ "${VERBOSE}" -eq 1 ]]; then
    printf '\n=== Build Settings (httpd -V) ===\n'
    docker run --rm --entrypoint httpd "${IMAGE_NAME}" -V
fi

printf '\n=== Related Apache Containers ===\n'
docker ps -a --filter "label=com.dockerlab.component=apache" --format 'table {{.ID}}\t{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
