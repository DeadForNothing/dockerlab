#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage: inspect.sh [OPTIONS]

Read-only inspection of the DockerLab Nginx image, labels, manifest hash,
configuration syntax, related containers, and Compose port bindings.

Options:
  --full-config   Also dump full expanded configuration (`nginx -T`)
  -h, --help      Show this help
EOF
}

FULL_CONFIG=0

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --full-config)
            FULL_CONFIG=1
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
EXPECTED_HASH="$(nginx_manifest_hash)"

if ! docker_image_exists "${IMAGE_NAME}"; then
    log_error "Image not built locally yet: ${IMAGE_NAME}"
    exit 1
fi

printf '=== DockerLab Nginx Image Metadata ===\n'
INSPECT_JSON="$(docker image inspect "${IMAGE_NAME}")"
INSPECT_JSON="${INSPECT_JSON}" EXPECTED_HASH="${EXPECTED_HASH}" python3 - <<'PY'
import json, os
img = json.loads(os.environ["INSPECT_JSON"])[0]
cfg = img.get("Config") or {}
labels = cfg.get("Labels") or {}
exp = os.environ["EXPECTED_HASH"]
act = labels.get("com.dockerlab.manifest.hash", "")
size_mb = img.get("Size", 0) / (1024 * 1024)
img_id = img.get("Id", "")[:19]
repo_tags = ", ".join(img.get("RepoTags") or [])
created = img.get("Created", "")
stop_sig = cfg.get("StopSignal")
hc = (cfg.get("Healthcheck") or {}).get("Test")
print(f"Image ID:       {img_id}")
print(f"Repo Tags:      {repo_tags}")
print(f"Size:           {size_mb:.1f} MB")
print(f"Created:        {created}")
print(f"Stop Signal:    {stop_sig}")
print(f"Healthcheck:    {hc}")
print("DockerLab Labels:")
for k in sorted(labels):
    if k.startswith("com.dockerlab."):
        print(f"  {k} = {labels[k]}")
status = "MATCH" if act == exp else "MISMATCH (stale)"
print(f"Hash Check:     {status} (expected={exp[:12]}, actual={act[:12]})")
PY

printf '\n=== Nginx Version & No-PHP Check ===\n'
docker run --rm --entrypoint sh "${IMAGE_NAME}" -c 'nginx -v 2>&1; if command -v php >/dev/null 2>&1; then echo "ERROR: PHP found inside Nginx image!"; exit 1; else echo "PHP inside Nginx: NO (clean)"; fi'

printf '\n=== Configuration Syntax Test (nginx -t) ===\n'
docker run --rm --entrypoint nginx "${IMAGE_NAME}" -t

if [[ "${FULL_CONFIG}" -eq 1 ]]; then
    printf '\n=== Expanded Configuration (nginx -T) ===\n'
    docker run --rm --entrypoint nginx "${IMAGE_NAME}" -T
fi

printf '\n=== Related Nginx Containers ===\n'
docker ps -a --filter "label=com.dockerlab.component=nginx" --format 'table {{.ID}}\t{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
