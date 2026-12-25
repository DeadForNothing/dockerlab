#!/usr/bin/env bash
# Shared utilities for DockerLab PHP Feature Profile System scripts.

DOCKERLAB_PHP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOCKERLAB_CONFIG_DIR="${DOCKERLAB_PHP_ROOT}/config"
DOCKERLAB_MANIFESTS_DIR="${DOCKERLAB_PHP_ROOT}/manifests"
DOCKERLAB_EXTENSIONS_DIR="${DOCKERLAB_PHP_ROOT}/extensions"
DOCKERLAB_PROFILES_DIR="${DOCKERLAB_PHP_ROOT}/profiles"
DOCKERLAB_SCRIPTS_DIR="${DOCKERLAB_PHP_ROOT}/scripts"

VERSIONS_MANIFEST="${DOCKERLAB_MANIFESTS_DIR}/versions.json"
CORE_MANIFEST="${DOCKERLAB_MANIFESTS_DIR}/core.json"
EXTENSIONS_MANIFEST="${DOCKERLAB_MANIFESTS_DIR}/extensions.json"

log_info() {
    printf '[dockerlab-php] %s\n' "$*" >&2
}

log_ok() {
    printf '[dockerlab-php][OK] %s\n' "$*" >&2
}

log_warn() {
    printf '[dockerlab-php][WARN] %s\n' "$*" >&2
}

log_error() {
    printf '[dockerlab-php][ERROR] %s\n' "$*" >&2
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

# Print supported PHP versions, one per line.
get_supported_versions() {
    python3 - "${VERSIONS_MANIFEST}" <<'PY'
import json, sys
with open(sys.argv[1], "r", encoding="utf-8") as f:
    data = json.load(f)
for ver, meta in data.get("versions", {}).items():
    if meta.get("status") == "supported":
        print(ver)
PY
}

# Print standard profile names from profiles/*.json, one per line.
get_standard_profiles() {
    python3 - "${DOCKERLAB_PROFILES_DIR}" <<'PY'
import glob, json, os, sys
pdir = sys.argv[1]
names = []
for path in sorted(glob.glob(os.path.join(pdir, "*.json"))):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    name = data.get("name") or os.path.splitext(os.path.basename(path))[0]
    names.append(name)
for name in names:
    print(name)
PY
}

# Return Docker image label value or empty string if missing.
docker_image_label() {
    local image="$1"
    local label_key="$2"
    docker image inspect --format "{{ index .Config.Labels \"${label_key}\" }}" "${image}" 2>/dev/null || true
}

docker_image_exists() {
    local image="$1"
    docker image inspect "${image}" >/dev/null 2>&1
}

docker_image_id() {
    local image="$1"
    docker image inspect --format '{{.Id}}' "${image}" 2>/dev/null || true
}

# Resolve a PHP version, optional profile name, optional project YAML config,
# and optional extension list into a normalized JSON object including canonical
# hash, expected base hash, tags, and live local image validation status.
#
# Usage:
#   resolve_spec_json <php_version_or_empty> <profile_or_empty> <config_or_empty> [ext1 ext2 ...]
resolve_spec_json() {
    local php_version="$1"
    local profile_name="$2"
    local config_path="$3"
    shift 3

    python3 - \
        "${DOCKERLAB_PHP_ROOT}" \
        "${php_version}" \
        "${profile_name}" \
        "${config_path}" \
        "$@" <<'PY'
import hashlib
import json
import os
import re
import subprocess
import sys

root = sys.argv[1]
php_version = sys.argv[2].strip()
profile_name = sys.argv[3].strip()
config_path = sys.argv[4].strip()
cli_extensions = sys.argv[5:]

versions_path = os.path.join(root, "manifests", "versions.json")
core_path = os.path.join(root, "manifests", "core.json")
ext_path = os.path.join(root, "manifests", "extensions.json")
profiles_dir = os.path.join(root, "profiles")
ext_dir = os.path.join(root, "extensions")
config_dir = os.path.join(root, "config")

def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def sha256_obj(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def parse_yaml_fallback(text):
    """Minimal YAML subset parser for DockerLab project configs when PyYAML is absent."""
    root_map = {}
    stack = [(-1, root_map)]
    lines = text.splitlines()
    for i, raw in enumerate(lines):
        stripped = raw.split("#", 1)[0].rstrip()
        if not stripped.strip():
            continue
        indent = len(stripped) - len(stripped.lstrip(" "))
        content = stripped.strip()
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if content.startswith("- "):
            val = content[2:].strip().strip('"').strip("'")
            if isinstance(parent, list):
                parent.append(val)
            else:
                die(f"Malformed YAML list item on line {i+1}: {raw}")
            continue
        if ":" not in content:
            die(f"Malformed YAML mapping on line {i+1}: {raw}")
        key, val = content.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val == "":
            # Peek next non-empty line to decide list vs dict
            next_is_list = False
            for nxt in lines[i+1:]:
                ns = nxt.split("#", 1)[0].rstrip()
                if not ns.strip():
                    continue
                if ns.strip().startswith("- "):
                    next_is_list = True
                break
            container = [] if next_is_list else {}
            parent[key] = container
            stack.append((indent, container))
        else:
            low = val.lower()
            if low == "true":
                parsed = True
            elif low == "false":
                parsed = False
            elif low in ("null", "~"):
                parsed = None
            else:
                parsed = val.strip('"').strip("'")
            parent[key] = parsed
    return root_map

def load_yaml(path):
    if not os.path.isfile(path):
        die(f"Project configuration file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
    except ImportError:
        data = parse_yaml_fallback(text)
    if not isinstance(data, dict):
        die(f"Project configuration must be a YAML mapping: {path}")
    return data

def docker_inspect(image):
    res = subprocess.run(
        ["docker", "image", "inspect", image],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    if res.returncode != 0:
        return None
    try:
        arr = json.loads(res.stdout)
        return arr[0] if arr else None
    except Exception:
        return None

versions_data = load_json(versions_path)
core_data = load_json(core_path)
ext_data = load_json(ext_path)

schema_version = str(versions_data.get("schema_version", 1))
manifest_version = str(ext_data.get("schema_version", 1))
registry = versions_data.get("registry", "dockerlab/php")
composer_cfg = versions_data.get("composer", {})
composer_version = str(composer_cfg.get("version", ""))
supported_versions = versions_data.get("versions", {})
ext_registry = ext_data.get("extensions", {})

project_meta = None
config_profile = ""
config_extensions = []

if config_path:
    cfg = load_yaml(config_path)
    proj = cfg.get("project") or {}
    php_cfg = cfg.get("php") or {}
    project_meta = {
        "name": proj.get("name"),
        "type": proj.get("type"),
        "webserver": (cfg.get("webserver") or {}).get("type"),
        "services": cfg.get("services") or {},
        "config_path": os.path.abspath(config_path),
    }
    if not php_version and php_cfg.get("version") is not None:
        php_version = str(php_cfg.get("version")).strip()
    if php_cfg.get("profile"):
        config_profile = str(php_cfg.get("profile")).strip()
    raw_cfg_exts = php_cfg.get("extensions") or []
    if not isinstance(raw_cfg_exts, list):
        die("php.extensions in project config must be a list.")
    config_extensions = [str(x).strip() for x in raw_cfg_exts if str(x).strip()]

if not profile_name and config_profile:
    profile_name = config_profile

if not php_version:
    die("PHP version is required (e.g. 8.3, 8.4, or 8.5).")

if php_version not in supported_versions:
    allowed = ", ".join(sorted(supported_versions.keys()))
    die(f"Unsupported PHP version '{php_version}'. Supported versions: {allowed}")

version_meta = supported_versions[php_version]
if version_meta.get("status") != "supported":
    die(f"PHP version '{php_version}' is not active (status={version_meta.get('status')}).")

requested_exts = []
incompatible_exts = []
effective_profile_name = ""
include_all_supported = False
profile_production_safe = True

if profile_name and profile_name.lower() != "custom":
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", profile_name):
        die(f"Invalid profile name: '{profile_name}'")
    pfile = os.path.join(profiles_dir, f"{profile_name}.json")
    if not os.path.isfile(pfile):
        die(f"Profile definition not found: {pfile}")
    pdata = load_json(pfile)
    pexts = pdata.get("extensions", [])
    if not isinstance(pexts, list):
        die(f"Profile '{profile_name}' has invalid extensions list.")
    include_all_supported = bool(pdata.get("include_all_supported", False))
    if "production_safe" in pdata:
        profile_production_safe = bool(pdata.get("production_safe"))
    if include_all_supported:
        for ext_name, ext_meta in sorted(ext_registry.items()):
            if ext_meta.get("status") != "supported":
                incompatible_exts.append(
                    {"name": ext_name, "reason": f"status={ext_meta.get('status', 'unknown')}"}
                )
                continue
            sup_vers = ext_meta.get("supported_php_versions", [])
            if php_version not in sup_vers:
                incompatible_exts.append(
                    {
                        "name": ext_name,
                        "reason": f"unsupported on PHP {php_version} (supported: {', '.join(sup_vers) or 'none'})",
                    }
                )
                continue
            requested_exts.append(ext_name)
    requested_exts.extend(str(x).strip() for x in pexts if str(x).strip())
    effective_profile_name = str(pdata.get("name") or profile_name)
elif profile_name.lower() == "custom":
    effective_profile_name = "custom"

requested_exts.extend(config_extensions)

for item in cli_extensions:
    for part in re.split(r"[,\s]+", item.strip()):
        if part:
            requested_exts.append(part)

# Expand dependencies, validate extensions & PHP version compatibility, deduplicate
core_names = {e["name"].lower() for e in core_data.get("extensions", [])}
resolved_set = set()
visiting = set()
skipped_core = []

def resolve_ext(name_raw):
    name = name_raw.strip().lower()
    if not name:
        return
    if name in core_names and name not in ext_registry:
        skipped_core.append(name)
        return
    if name in resolved_set:
        return
    if name in visiting:
        die(f"Circular extension dependency detected involving '{name}'.")
    if name not in ext_registry:
        available = ", ".join(sorted(ext_registry.keys()))
        die(f"Unknown PHP extension '{name}'. Available optional/dev extensions: {available}")
    meta = ext_registry[name]
    if meta.get("status") != "supported":
        die(f"Extension '{name}' is not supported (status={meta.get('status')}).")
    if php_version not in meta.get("supported_php_versions", []):
        sup = ", ".join(meta.get("supported_php_versions", []))
        die(f"Extension '{name}' is not compatible with PHP {php_version} (supported: {sup}).")
    visiting.add(name)
    for dep in meta.get("depends_on", []):
        resolve_ext(dep)
    visiting.remove(name)
    resolved_set.add(name)

for ext in requested_exts:
    resolve_ext(ext)

sorted_exts = sorted(resolved_set)

# Base manifest hash captures everything baked into the base image
base_inputs = {
    "schema_version": schema_version,
    "php_version": php_version,
    "version_meta": version_meta,
    "composer": composer_cfg,
    "core": core_data,
    "dockerfile": sha256_file(os.path.join(root, "Dockerfile")),
    "config_php_ini": sha256_file(os.path.join(config_dir, "php.ini")),
    "config_dev_ini": sha256_file(os.path.join(config_dir, "development.ini")),
    "config_prod_ini": sha256_file(os.path.join(config_dir, "production.ini")),
}
base_hash = sha256_obj(base_inputs)
base_hash_short = base_hash[:12]

base_tag = f"{registry}:{version_meta.get('base_tag', f'{php_version}-base')}"

# Check base image status
base_info = docker_inspect(base_tag)
if base_info is None:
    base_status = "missing"
    base_id = None
    base_actual_hash = None
else:
    labels = (base_info.get("Config") or {}).get("Labels") or {}
    base_actual_hash = labels.get("org.dockerlab.manifest.hash")
    base_id = base_info.get("Id")
    if (
        labels.get("org.dockerlab.managed") == "true"
        and labels.get("org.dockerlab.role") == "base"
        and labels.get("org.dockerlab.php.version") == php_version
        and base_actual_hash == base_hash
    ):
        base_status = "valid"
    else:
        base_status = "stale"

# Profile hash captures PHP version, base hash, sorted extensions, each extension's
# manifest definition + installer script hash, and shared installer/Dockerfile.profile hashes.
ext_def_hashes = {}
for name in sorted_exts:
    meta = ext_registry[name]
    installer = meta.get("installer") or ""
    installer_path = os.path.join(ext_dir, installer)
    if not os.path.isfile(installer_path):
        die(f"Installer script missing for extension '{name}': {installer_path}")
    ext_def_hashes[name] = {
        "manifest": meta,
        "installer_sha256": sha256_file(installer_path),
    }

profile_inputs = {
    "schema_version": schema_version,
    "manifest_version": manifest_version,
    "php_version": php_version,
    "base_manifest_hash": base_hash,
    "extensions": sorted_exts,
    "extension_definitions": ext_def_hashes,
    "shared_install_sh": sha256_file(os.path.join(ext_dir, "install.sh")),
    "shared_helpers_sh": sha256_file(os.path.join(ext_dir, "_helpers.sh")),
    "dockerfile_profile": sha256_file(os.path.join(root, "Dockerfile.profile")),
}
profile_hash = sha256_obj(profile_inputs)
profile_hash_short = profile_hash[:12]

alias_tags = []
if not sorted_exts:
    canonical_tag = base_tag
    slug_tag = base_tag
    expected_role = "base"
    if effective_profile_name and effective_profile_name not in ("base", "custom"):
        alias_tags.append(f"{registry}:{php_version}-{effective_profile_name}")
else:
    canonical_tag = f"{registry}:{php_version}-p-{profile_hash_short}"
    slug = "-".join(sorted_exts)
    slug_tag = f"{registry}:{php_version}-{slug}" if len(slug) <= 80 else canonical_tag
    expected_role = "profile"
    if slug_tag != canonical_tag:
        alias_tags.append(slug_tag)
    if effective_profile_name and effective_profile_name not in ("base", "custom"):
        named_tag = f"{registry}:{php_version}-{effective_profile_name}"
        if named_tag not in alias_tags:
            alias_tags.append(named_tag)

# Check canonical image status
canon_info = docker_inspect(canonical_tag)
if not sorted_exts:
    profile_status = base_status
    profile_id = base_id
    actual_profile_hash = base_actual_hash
else:
    if canon_info is None:
        profile_status = "missing"
        profile_id = None
        actual_profile_hash = None
    else:
        labels = (canon_info.get("Config") or {}).get("Labels") or {}
        actual_profile_hash = labels.get("org.dockerlab.profile.hash")
        profile_id = canon_info.get("Id")
        if (
            labels.get("org.dockerlab.managed") == "true"
            and labels.get("org.dockerlab.role") == "profile"
            and labels.get("org.dockerlab.php.version") == php_version
            and labels.get("org.dockerlab.base.hash") == base_hash
            and actual_profile_hash == profile_hash
        ):
            profile_status = "valid"
        else:
            profile_status = "stale"

# Also check if any existing alias tag currently points to a stale/different image
alias_statuses = {}
for tag in alias_tags:
    info = docker_inspect(tag)
    if info is None:
        alias_statuses[tag] = {"status": "missing", "image_id": None, "actual_hash": None}
        continue
    labels = (info.get("Config") or {}).get("Labels") or {}
    if not sorted_exts:
        ok = (
            labels.get("org.dockerlab.managed") == "true"
            and labels.get("org.dockerlab.manifest.hash") == base_hash
        )
        ah = labels.get("org.dockerlab.manifest.hash")
    else:
        ok = (
            labels.get("org.dockerlab.managed") == "true"
            and labels.get("org.dockerlab.profile.hash") == profile_hash
            and labels.get("org.dockerlab.base.hash") == base_hash
        )
        ah = labels.get("org.dockerlab.profile.hash")
    alias_statuses[tag] = {
        "status": "valid" if ok else "stale",
        "image_id": info.get("Id"),
        "actual_hash": ah,
    }

primary_tag = slug_tag if (alias_tags and slug_tag in alias_tags) else canonical_tag

result = {
    "schema_version": schema_version,
    "manifest_version": manifest_version,
    "registry": registry,
    "php_version": php_version,
    "composer_version": composer_version,
    "profile_name": effective_profile_name or None,
    "include_all_supported": include_all_supported,
    "production_safe": profile_production_safe,
    "incompatible_extensions": incompatible_exts,
    "role": expected_role,
    "extensions": sorted_exts,
    "skipped_core_extensions": sorted(set(skipped_core)),
    "base_image_source": version_meta.get("base_image"),
    "base_tag": base_tag,
    "base_manifest_hash": base_hash,
    "base_manifest_hash_short": base_hash_short,
    "base_status": base_status,
    "base_image_id": base_id,
    "canonical_tag": canonical_tag,
    "primary_tag": primary_tag,
    "alias_tags": alias_tags,
    "alias_statuses": alias_statuses,
    "profile_hash": profile_hash,
    "profile_hash_short": profile_hash_short,
    "profile_status": profile_status,
    "profile_image_id": profile_id,
    "actual_profile_hash": actual_profile_hash,
    "project": project_meta,
}

print(json.dumps(result, indent=2))
PY
}
