#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

require_cmd python3

python3 - "${DOCKERLAB_PROFILES_DIR}" "${VERSIONS_MANIFEST}" "${SCRIPT_DIR}/resolve-profile.sh" <<'PY'
import glob, json, os, subprocess, sys

pdir, vpath, resolver = sys.argv[1], sys.argv[2], sys.argv[3]
with open(vpath, "r", encoding="utf-8") as f:
    versions = [v for v, m in json.load(f).get("versions", {}).items() if m.get("status") == "supported"]

profile_files = sorted(glob.glob(os.path.join(pdir, "*.json")))
print(f"{'PROFILE':<15} {'EXTENSIONS':<30} {'STATUS BY PHP VERSION'}")
print("-" * 92)

for path in profile_files:
    with open(path, "r", encoding="utf-8") as f:
        p = json.load(f)
    name = p.get("name") or os.path.splitext(os.path.basename(path))[0]
    if p.get("include_all_supported"):
        exts = "auto (all supported)"
    else:
        exts = ", ".join(p.get("extensions", [])) or "(core only)"
    statuses = []
    for v in versions:
        res = subprocess.run(
            [resolver, "--json", "--php", v, "--profile", name],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        if res.returncode == 0:
            d = json.loads(res.stdout)
            statuses.append(f"{v}:{d['profile_status']}")
        else:
            statuses.append(f"{v}:error")
    print(f"{name:<15} {exts:<30} {'  '.join(statuses)}")
    if p.get("description"):
        print(f"                └─ {p['description']}")
PY
