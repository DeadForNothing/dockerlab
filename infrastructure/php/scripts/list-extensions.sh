#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

require_cmd python3

python3 - "${CORE_MANIFEST}" "${EXTENSIONS_MANIFEST}" <<'PY'
import json, sys

with open(sys.argv[1], "r", encoding="utf-8") as f:
    core = json.load(f)
with open(sys.argv[2], "r", encoding="utf-8") as f:
    reg = json.load(f)

print("=== Core Extensions (installed in every base image) ===")
print(f"{'NAME':<14} {'METHOD':<34} {'PHP VERSIONS'}")
print("-" * 68)
for e in core.get("extensions", []):
    vers = ", ".join(e.get("supported_php_versions", []))
    print(f"{e['name']:<14} {e.get('install_method', ''):<34} {vers}")

print("")
print("=== Optional & Development Extensions (installed in profiles) ===")
print(f"{'NAME':<12} {'TYPE':<12} {'VERSION':<10} {'METHOD':<24} {'PHP':<14} {'STATUS'}")
print("-" * 86)
for name, e in sorted(reg.get("extensions", {}).items()):
    vers = ",".join(e.get("supported_php_versions", []))
    deps = ", ".join(e.get("depends_on", []))
    print(f"{name:<12} {e.get('type',''):<12} {e.get('version',''):<10} {e.get('install_method',''):<24} {vers:<14} {e.get('status','')}")
    if deps:
        print(f"             └─ depends_on: {deps}")
PY
