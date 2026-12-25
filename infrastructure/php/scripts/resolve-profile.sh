#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage:
  resolve-profile.sh [OPTIONS] <php_version> [ext1 ext2 ...]
  resolve-profile.sh [OPTIONS] --php <php_version> --profile <name> [ext1 ...]
  resolve-profile.sh [OPTIONS] --config <project.yaml>

Resolves a PHP version, extension list, named profile, or project YAML file
into its canonical DockerLab image tag, hash, and local cache status.

Options:
  --php <ver>       PHP version (e.g. 8.3, 8.4, 8.5)
  --profile <name>  Named profile from profiles/<name>.json (or "custom")
  --config <file>   Project YAML configuration file
  --json            Output full JSON metadata
  --image-only      Output only the resolved primary image tag
  --canonical-only  Output only the immutable canonical image tag
  -h, --help        Show this help
EOF
}

PHP_VERSION=""
PROFILE_NAME=""
CONFIG_PATH=""
MODE="human"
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
        --json)
            MODE="json"
            shift
            ;;
        --image-only)
            MODE="image"
            shift
            ;;
        --canonical-only)
            MODE="canonical"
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

# Support positional profile shorthand like `./scripts/resolve-profile.sh 8.3 full`
if [[ -z "${PROFILE_NAME}" && -z "${CONFIG_PATH}" && "${#EXTENSIONS[@]}" -eq 1 ]]; then
    CAND="${EXTENSIONS[0]}"
    if [[ -f "${DOCKERLAB_PROFILES_DIR}/${CAND}.json" ]]; then
        PROFILE_NAME="${CAND}"
        EXTENSIONS=()
    fi
fi

require_cmd python3
SPEC_JSON="$(resolve_spec_json "${PHP_VERSION}" "${PROFILE_NAME}" "${CONFIG_PATH}" "${EXTENSIONS[@]}")"

case "${MODE}" in
    json)
        printf '%s\n' "${SPEC_JSON}"
        ;;
    image)
        python3 -c 'import json,sys; print(json.load(sys.stdin)["primary_tag"])' <<< "${SPEC_JSON}"
        ;;
    canonical)
        python3 -c 'import json,sys; print(json.load(sys.stdin)["canonical_tag"])' <<< "${SPEC_JSON}"
        ;;
    human)
        SPEC_JSON="${SPEC_JSON}" python3 - <<'PY'
import json, os
d = json.loads(os.environ["SPEC_JSON"])
proj = d.get("project")
if proj:
    print(f"Project:        {proj.get('name')} ({proj.get('type')})")
    print(f"Config File:    {proj.get('config_path')}")
    if proj.get("webserver"):
        print(f"Webserver:      {proj.get('webserver')} (config only)")
print(f"PHP Version:    {d['php_version']}")
print(f"Profile:        {d.get('profile_name') or 'dynamic'}")
exts = ", ".join(d["extensions"]) if d["extensions"] else "(core only)"
print(f"Extensions:     {exts}")
if d.get("skipped_core_extensions"):
    print(f"In Base (core): {', '.join(d['skipped_core_extensions'])}")
if d.get("incompatible_extensions"):
    inc = ", ".join(f"{i['name']} ({i['reason']})" for i in d["incompatible_extensions"])
    print(f"Incompatible:   {inc}")
if d.get("production_safe") is False:
    print("Warning:        Development profile (NOT recommended for production)")
print(f"Base Image:     {d['base_tag']} [{d['base_status'].upper()}] (hash={d['base_manifest_hash_short']})")
print(f"Canonical Tag:  {d['canonical_tag']} [{d['profile_status'].upper()}]")
print(f"Primary Tag:    {d['primary_tag']}")
if d.get("alias_tags"):
    parts = []
    for t in d["alias_tags"]:
        st = d["alias_statuses"][t]["status"].upper()
        parts.append(f"{t} [{st}]")
    print(f"Alias Tags:     {', '.join(parts)}")
print(f"Profile Hash:   {d['profile_hash_short']}")
PY
        ;;
esac
