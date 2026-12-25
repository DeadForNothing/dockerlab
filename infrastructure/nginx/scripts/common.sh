#!/usr/bin/env bash
# Shared utilities for DockerLab independent Nginx infrastructure scripts.

DOCKERLAB_NGINX_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NGINX_MANIFEST="${DOCKERLAB_NGINX_ROOT}/manifests/nginx.json"

log_info() {
    printf '[dockerlab-nginx] %s\n' "$*" >&2
}

log_ok() {
    printf '[dockerlab-nginx][OK] %s\n' "$*" >&2
}

log_warn() {
    printf '[dockerlab-nginx][WARN] %s\n' "$*" >&2
}

log_error() {
    printf '[dockerlab-nginx][ERROR] %s\n' "$*" >&2
}

require_cmd() {
    local cmd="$1"
    if ! command -v "${cmd}" >/dev/null 2>&1; then
        log_error "Required command not found: ${cmd}"
        exit 1
    fi
}

require_runtime() {
    require_cmd docker
    require_cmd python3
    if ! docker info >/dev/null 2>&1; then
        log_error "Docker daemon is not reachable. Ensure Docker is running."
        exit 1
    fi
}

manifest_field() {
    local dotted="$1"
    python3 - "${NGINX_MANIFEST}" "${dotted}" <<'PY'
import json, sys
with open(sys.argv[1], "r", encoding="utf-8") as f:
    cur = json.load(f)
for part in sys.argv[2].split("."):
    cur = cur[part]
print(cur)
PY
}

nginx_manifest_hash() {
    python3 - "${DOCKERLAB_NGINX_ROOT}" <<'PY'
import hashlib, json, os, sys

root = sys.argv[1]

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def hash_dir(subdir):
    out = {}
    base = os.path.join(root, subdir)
    for dp, _, fns in os.walk(base):
        for fn in sorted(fns):
            fp = os.path.join(dp, fn)
            rel = os.path.relpath(fp, root).replace(os.sep, "/")
            out[rel] = sha256_file(fp)
    return dict(sorted(out.items()))

payload = {
    "manifest": sha256_file(os.path.join(root, "manifests", "nginx.json")),
    "dockerfile": sha256_file(os.path.join(root, "Dockerfile")),
    "config": hash_dir("config"),
    "snippets": hash_dir("snippets"),
    "templates": hash_dir("templates"),
    "conf_d": hash_dir("conf.d"),
}
raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
print(hashlib.sha256(raw).hexdigest())
PY
}

docker_image_exists() {
    docker image inspect "$1" >/dev/null 2>&1
}

docker_image_label() {
    local image="$1"
    local key="$2"
    docker image inspect --format "{{ index .Config.Labels \"${key}\" }}" "${image}" 2>/dev/null || true
}
