#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/common.sh"

usage() {
    cat <<'EOF'
Usage: clean.sh [MODE] [SCOPE] [OPTIONS]

DockerLab Safe Cleanup & Audit Tool.

DEFAULT MODE IS ALWAYS DRY-RUN: running `./scripts/clean.sh` with no flags
prints a full read-only audit report and deletes NOTHING.

Ownership is determined strictly via Docker labels (`org.dockerlab.managed=true`,
`com.dockerlab.managed=true`, or Compose project labels) — never by substring
matching on names alone. Volumes, databases, and non-DockerLab resources are
EXCLUDED from deletion.

Scopes (for report filtering or targeted execution):
  --stale           Target only outdated DockerLab PHP images (hash mismatch)
  --images          Target all unused DockerLab-managed PHP images
  --report          Show full audit report (images, cache, containers, volumes, networks)

Execution options:
  --dry-run         Explicit read-only audit mode (default)
  --execute         Actually delete eligible DockerLab PHP images (requires --stale or --images)
  --yes, -y         Skip interactive confirmation prompt (only with --execute)
  --json            Output report as JSON (read-only)
  -h, --help        Show this help

Examples:
  ./scripts/clean.sh                         # Full safe dry-run audit report
  ./scripts/clean.sh --stale                 # Dry-run showing only stale PHP images
  ./scripts/clean.sh --stale --execute       # Interactively remove stale PHP images only
  ./scripts/clean.sh --images --execute      # Interactively remove unused DockerLab PHP images
EOF
}

SCOPE="all"
EXECUTE=0
ASSUME_YES=0
JSON_MODE=0
EXPLICIT_SCOPE=0

while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --stale)
            SCOPE="stale"
            EXPLICIT_SCOPE=1
            shift
            ;;
        --images)
            SCOPE="images"
            EXPLICIT_SCOPE=1
            shift
            ;;
        --report)
            SCOPE="all"
            shift
            ;;
        --dry-run)
            EXECUTE=0
            shift
            ;;
        --execute)
            EXECUTE=1
            shift
            ;;
        --yes|-y)
            ASSUME_YES=1
            shift
            ;;
        --json)
            JSON_MODE=1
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

if [[ "${EXECUTE}" -eq 1 && "${EXPLICIT_SCOPE}" -eq 0 ]]; then
    log_error "--execute requires an explicit scope: --stale or --images"
    log_error "Volumes, networks, and non-DockerLab resources are never deleted by this script."
    exit 1
fi

if [[ "${EXECUTE}" -eq 1 && "${JSON_MODE}" -eq 1 ]]; then
    log_error "--json cannot be combined with --execute."
    exit 1
fi

require_runtime

PLAN_JSON="$(python3 - "${DOCKERLAB_PHP_ROOT}" "${SCOPE}" "${SCRIPT_DIR}/resolve-profile.sh" <<'PY'
import glob, json, os, subprocess, sys

root = sys.argv[1]
scope = sys.argv[2]
resolver = sys.argv[3]

def run_json_lines(cmd):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if res.returncode != 0:
        return []
    out = []
    for line in res.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out

def is_dockerlab_labels(labels):
    if not isinstance(labels, dict):
        return False
    return (
        labels.get("org.dockerlab.managed") == "true"
        or labels.get("com.dockerlab.managed") == "true"
    )

def parse_size_mb(size_str):
    if not size_str:
        return 0.0
    s = str(size_str).strip()
    for unit, mult in (("GB", 1024.0), ("MB", 1.0), ("kB", 1/1024.0), ("KB", 1/1024.0), ("B", 1/(1024.0*1024.0))):
        if s.endswith(unit):
            try:
                return float(s[:-len(unit)].strip()) * mult
            except ValueError:
                return 0.0
    return 0.0

# 1. Inspect ALL containers (running & stopped) to detect image/volume/network ownership
ps_rows = run_json_lines(["docker", "ps", "-a", "--format", "{{json .}}"])
in_use_image_ids = {}
stopped_dockerlab_containers = []
running_dockerlab_containers = []
volume_containers = {}
network_containers = {}

for row in ps_rows:
    cid = row.get("ID", "")
    insp = subprocess.run(
        ["docker", "container", "inspect", cid],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    if insp.returncode != 0:
        continue
    info = json.loads(insp.stdout)[0]
    img_id = info.get("Image", "")
    name = (info.get("Name") or cid).lstrip("/")
    state = (info.get("State") or {}).get("Status", "unknown")
    labels = (info.get("Config") or {}).get("Labels") or {}
    compose_project = labels.get("com.docker.compose.project", "")

    entry = f"{name} ({state})"
    in_use_image_ids.setdefault(img_id, []).append(entry)

    for m in info.get("Mounts") or []:
        if m.get("Type") == "volume" and m.get("Name"):
            volume_containers.setdefault(m["Name"], []).append(entry)

    for net_name in ((info.get("NetworkSettings") or {}).get("Networks") or {}).keys():
        network_containers.setdefault(net_name, []).append(entry)

    if is_dockerlab_labels(labels) or compose_project.startswith("dockerlab"):
        c_rec = {
            "id": cid[:12],
            "name": name,
            "state": state,
            "image": row.get("Image", ""),
            "compose_project": compose_project or None,
        }
        if state == "running":
            running_dockerlab_containers.append(c_rec)
        else:
            stopped_dockerlab_containers.append(c_rec)

# 2. Compute valid canonical image IDs from current manifests/profiles
valid_ids = set()
with open(os.path.join(root, "manifests", "versions.json"), "r", encoding="utf-8") as f:
    versions = [v for v, m in json.load(f).get("versions", {}).items() if m.get("status") == "supported"]
profiles = []
for pfile in sorted(glob.glob(os.path.join(root, "profiles", "*.json"))):
    with open(pfile, "r", encoding="utf-8") as f:
        pd = json.load(f)
    profiles.append(pd.get("name") or os.path.splitext(os.path.basename(pfile))[0])

for v in versions:
    for p in profiles:
        r = subprocess.run(
            [resolver, "--json", "--php", v, "--profile", p],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        )
        if r.returncode == 0:
            d = json.loads(r.stdout)
            if d.get("base_status") == "valid" and d.get("base_image_id"):
                valid_ids.add(d["base_image_id"])
            if d.get("profile_status") == "valid" and d.get("profile_image_id"):
                valid_ids.add(d["profile_image_id"])

# 3. Collect DockerLab-managed PHP images (supports both org.dockerlab.* and com.dockerlab.*)
img_ids_raw = []
for lbl in ("org.dockerlab.managed=true", "com.dockerlab.managed=true"):
    res = subprocess.run(
        ["docker", "images", "--filter", f"label={lbl}", "--filter", "label=org.dockerlab.component=php", "--format", "{{.ID}}"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    if res.returncode == 0:
        img_ids_raw.extend(res.stdout.splitlines())
    res2 = subprocess.run(
        ["docker", "images", "--filter", f"label={lbl}", "--filter", "label=com.dockerlab.component=php", "--format", "{{.ID}}"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    if res2.returncode == 0:
        img_ids_raw.extend(res2.stdout.splitlines())

seen_ids = set()
managed_images = []
stale_images = []
shared_images = []
eligible_for_removal = []
protected_in_use = []

for sid in img_ids_raw:
    sid = sid.strip()
    if not sid:
        continue
    insp = subprocess.run(
        ["docker", "image", "inspect", sid],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    if insp.returncode != 0:
        continue
    img = json.loads(insp.stdout)[0]
    fid = img["Id"]
    if fid in seen_ids:
        continue
    seen_ids.add(fid)

    tags = img.get("RepoTags") or [fid[:19]]
    size_mb = round(img.get("Size", 0) / (1024 * 1024), 1)
    labels = (img.get("Config") or {}).get("Labels") or {}
    role = labels.get("org.dockerlab.role") or labels.get("com.dockerlab.role") or "unknown"
    php_ver = labels.get("org.dockerlab.php.version") or labels.get("com.dockerlab.version") or "unknown"
    is_valid = fid in valid_ids
    # Also validate dynamic extension combinations (not tied to a named profile JSON)
    if not is_valid and role == "profile" and php_ver != "unknown":
        exts_csv = (labels.get("org.dockerlab.extensions") or "").strip()
        if exts_csv:
            ext_args = [e for e in exts_csv.split(",") if e]
            r = subprocess.run(
                [resolver, "--json", php_ver, *ext_args],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            )
            if r.returncode == 0:
                rd = json.loads(r.stdout)
                if rd.get("profile_status") == "valid" and rd.get("profile_image_id") == fid:
                    is_valid = True
    used_by = in_use_image_ids.get(fid, [])
    is_shared = len(tags) > 1 or len(used_by) > 1 or role == "base"

    rec = {
        "id": fid,
        "short_id": fid[:19],
        "tags": tags,
        "size_mb": size_mb,
        "role": role,
        "php_version": php_ver,
        "valid": is_valid,
        "used_by": used_by,
        "shared": is_shared,
    }
    managed_images.append(rec)
    if not is_valid:
        stale_images.append(rec)
    if is_shared:
        shared_images.append(rec)
    if used_by:
        protected_in_use.append(rec)
    else:
        if scope == "stale":
            if not is_valid:
                eligible_for_removal.append(rec)
        else:
            eligible_for_removal.append(rec)

# 4. Inspect Volumes (label-based ownership only; ALWAYS protected from deletion by this script)
vol_rows = run_json_lines(["docker", "volume", "ls", "--format", "{{json .}}"])
dockerlab_volumes = []
external_volumes = []
for vrow in vol_rows:
    vname = vrow.get("Name", "")
    insp = subprocess.run(
        ["docker", "volume", "inspect", vname],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    if insp.returncode != 0:
        continue
    vinfo = json.loads(insp.stdout)[0]
    labels = vinfo.get("Labels") or {}
    compose_proj = labels.get("com.docker.compose.project", "")
    rec = {
        "name": vname,
        "driver": vinfo.get("Driver", "local"),
        "mountpoint": vinfo.get("Mountpoint", ""),
        "compose_project": compose_proj or None,
        "labels_managed": is_dockerlab_labels(labels),
        "attached_containers": volume_containers.get(vname, []),
    }
    if rec["labels_managed"] or compose_proj.startswith("dockerlab"):
        dockerlab_volumes.append(rec)
    else:
        external_volumes.append(rec)

# 5. Inspect Networks (skip built-in bridge/host/none; label-based ownership)
net_rows = run_json_lines(["docker", "network", "ls", "--format", "{{json .}}"])
dockerlab_networks = []
other_networks = []
for nrow in net_rows:
    nname = nrow.get("Name", "")
    if nname in ("bridge", "host", "none"):
        continue
    insp = subprocess.run(
        ["docker", "network", "inspect", nname],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    if insp.returncode != 0:
        continue
    ninfo = json.loads(insp.stdout)[0]
    labels = ninfo.get("Labels") or {}
    compose_proj = labels.get("com.docker.compose.project", "")
    rec = {
        "name": nname,
        "driver": ninfo.get("Driver", ""),
        "compose_project": compose_proj or None,
        "labels_managed": is_dockerlab_labels(labels),
        "attached_containers": network_containers.get(nname, []),
    }
    if rec["labels_managed"] or compose_proj.startswith("dockerlab"):
        dockerlab_networks.append(rec)
    else:
        other_networks.append(rec)

# 6. Docker disk usage & build cache summary
df_rows = run_json_lines(["docker", "system", "df", "--format", "{{json .}}"])
build_cache_summary = None
images_df_summary = None
for d in df_rows:
    t = d.get("Type", "")
    if t == "Build Cache":
        build_cache_summary = d
    elif t == "Images":
        images_df_summary = d

reclaimable_eligible_mb = round(sum(i["size_mb"] for i in eligible_for_removal), 1)
total_managed_mb = round(sum(i["size_mb"] for i in managed_images), 1)
stale_mb = round(sum(i["size_mb"] for i in stale_images), 1)

print(json.dumps({
    "scope": scope,
    "managed_images": managed_images,
    "stale_images": stale_images,
    "shared_images": shared_images,
    "protected_in_use_images": protected_in_use,
    "eligible_for_removal": eligible_for_removal,
    "running_dockerlab_containers": running_dockerlab_containers,
    "stopped_dockerlab_containers": stopped_dockerlab_containers,
    "dockerlab_volumes": dockerlab_volumes,
    "external_volumes": external_volumes,
    "dockerlab_networks": dockerlab_networks,
    "other_networks": other_networks,
    "build_cache": build_cache_summary,
    "images_disk_usage": images_df_summary,
    "summary": {
        "managed_image_count": len(managed_images),
        "managed_image_total_mb": total_managed_mb,
        "stale_image_count": len(stale_images),
        "stale_image_mb": stale_mb,
        "eligible_count": len(eligible_for_removal),
        "eligible_mb": reclaimable_eligible_mb,
        "shared_image_count": len(shared_images),
        "stopped_dockerlab_container_count": len(stopped_dockerlab_containers),
        "dockerlab_volume_count": len(dockerlab_volumes),
        "external_volume_count": len(external_volumes),
        "dockerlab_network_count": len(dockerlab_networks),
    },
}, indent=2))
PY
)"

if [[ "${JSON_MODE}" -eq 1 ]]; then
    printf '%s\n' "${PLAN_JSON}"
    exit 0
fi

PLAN_JSON="${PLAN_JSON}" EXECUTE="${EXECUTE}" python3 - <<'PY'
import json, os

d = json.loads(os.environ["PLAN_JSON"])
s = d["summary"]
execute = os.environ["EXECUTE"] == "1"

mode_label = "EXECUTE MODE" if execute else "DRY-RUN (READ-ONLY REPORT — NOTHING WILL BE DELETED)"
print(f"=== DockerLab Safe Cleanup [{mode_label}] (scope={d['scope']}) ===\n")

print(f"Managed PHP Images:         {s['managed_image_count']} ({s['managed_image_total_mb']} MB logical sum; shared layers deduplicated on disk)")
for img in d["managed_images"]:
    st = "VALID" if img["valid"] else "STALE"
    sh = " [SHARED]" if img["shared"] else ""
    print(f"  - [{st}]{sh} {', '.join(img['tags'])}  ({img['size_mb']} MB)")

print(f"\nStale DockerLab Images:     {s['stale_image_count']} ({s['stale_image_mb']} MB)")
if not d["stale_images"]:
    print("  (none)")
else:
    for img in d["stale_images"]:
        print(f"  - {', '.join(img['tags'])}  ({img['size_mb']} MB)")

print(f"\nShared Resources:           {s['shared_image_count']} image(s) tagged by multiple profiles or used as base")

print(f"\nDockerLab Containers:       {len(d['running_dockerlab_containers'])} running, {s['stopped_dockerlab_container_count']} stopped")
for c in d["stopped_dockerlab_containers"]:
    print(f"  - [STOPPED] {c['name']} ({c['image']})")

print(f"\nDockerLab Volumes (PROTECTED — never deleted by this script): {s['dockerlab_volume_count']}")
if not d["dockerlab_volumes"]:
    print("  (none with explicit DockerLab labels)")
else:
    for v in d["dockerlab_volumes"]:
        att = ", ".join(v["attached_containers"]) or "no container currently attached"
        print(f"  - {v['name']}  [project={v['compose_project'] or 'none'}]  ({att})")

if d["external_volumes"]:
    print(f"\nExternal / Compose Volumes (UNMANAGED — strictly protected): {s['external_volume_count']}")
    for v in d["external_volumes"]:
        att = ", ".join(v["attached_containers"]) or "no container currently attached (DO NOT assume unused!)"
        print(f"  - {v['name']}  [project={v['compose_project'] or 'none'}]  ({att})")

print(f"\nDockerLab Networks (PROTECTED — never deleted by this script): {s['dockerlab_network_count']}")
if not d["dockerlab_networks"]:
    print("  (none with explicit DockerLab labels)")
else:
    for n in d["dockerlab_networks"]:
        print(f"  - {n['name']}  (driver={n['driver']})")

bc = d.get("build_cache")
if bc:
    print(f"\nBuild Cache (global Docker Engine; report only): total={bc.get('Size')} | reclaimable={bc.get('Reclaimable')}")

if d["protected_in_use_images"]:
    print("\nProtected In-Use Images (skipped):")
    for img in d["protected_in_use_images"]:
        print(f"  - {', '.join(img['tags'])}  [used by: {', '.join(img['used_by'])}]")

print(f"\nEligible for Removal (scope={d['scope']}): {s['eligible_count']} image(s) (~{s['eligible_mb']} MB)")
if not d["eligible_for_removal"]:
    print("  (none)")
else:
    for img in d["eligible_for_removal"]:
        print(f"  - {', '.join(img['tags'])}  ({img['size_mb']} MB)")
PY

ELIGIBLE_COUNT="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["summary"]["eligible_count"])' <<< "${PLAN_JSON}")"

if [[ "${EXECUTE}" -eq 0 ]]; then
    log_info "Dry-run complete. No images, containers, volumes, networks, or caches were modified."
    if [[ "${ELIGIBLE_COUNT}" -gt 0 ]]; then
        if [[ "${SCOPE}" == "stale" ]]; then
            log_info "To remove eligible stale images interactively, run: ./scripts/clean.sh --stale --execute"
        else
            log_info "To remove eligible PHP images interactively, run: ./scripts/clean.sh --images --execute"
        fi
    fi
    exit 0
fi

if [[ "${ELIGIBLE_COUNT}" -eq 0 ]]; then
    log_ok "No eligible DockerLab PHP images to remove."
    exit 0
fi

if [[ "${ASSUME_YES}" -eq 0 ]]; then
    printf '\nDelete ONLY the %s DockerLab PHP image(s) listed under "Eligible for Removal"?\n' "${ELIGIBLE_COUNT}"
    printf 'No volumes, databases, networks, or non-DockerLab images will be touched. [y/N]: '
    read -r REPLY
    if [[ ! "${REPLY}" =~ ^[Yy]$ ]]; then
        log_info "Aborted by user. Nothing was deleted."
        exit 0
    fi
fi

mapfile -t TARGET_IDS < <(python3 -c '
import json, sys
for item in json.load(sys.stdin)["eligible_for_removal"]:
    print(item["id"])
' <<< "${PLAN_JSON}")

for img_id in "${TARGET_IDS[@]}"; do
    mapfile -t TAGS < <(docker image inspect --format '{{range .RepoTags}}{{println .}}{{end}}' "${img_id}" 2>/dev/null || true)
    for t in "${TAGS[@]}"; do
        [[ -z "${t}" || "${t}" == "<none>:<none>" ]] && continue
        docker rmi "${t}"
    done
    if docker image inspect "${img_id}" >/dev/null 2>&1; then
        docker rmi "${img_id}"
    fi
done

log_ok "Cleanup complete. Volumes, databases, networks, and non-DockerLab images were untouched."
