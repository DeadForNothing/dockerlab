"""Official Docker Hub image allowlist, strict tag validation, and 24h local tag cache."""

from __future__ import annotations

import gzip
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DEFAULT_TEMPLATES_DIR, DOCKERLAB_ROOT, INFRA_DIR, INFRA_SERVICES_JSON, VOLUME_PREFIX, get_templates_dir, load_yaml, read_env_file

IMAGE_POLICY_PATH = INFRA_DIR / "image-policy.json"
PROTECTED_VOLUMES = {
    "dockerlab_mariadb_data",
    "dockerlab_postgres_data",
    "dockerlab_redis_data",
}
CACHE_DIR = Path(os.environ.get("DOCKERLAB_CACHE_DIR", str(Path.home() / ".dockerlab" / "cache" / "tags"))).expanduser()
DEFAULT_TTL_SECONDS = 86400
_FORBIDDEN_TAG_SUBSTR = ("/", ":", "@", "..", ";", "$", "`", "\\", " ", "\t", "\n", "\r")


def load_policy() -> dict[str, Any]:
    if not IMAGE_POLICY_PATH.is_file():
        raise FileNotFoundError(f"Image policy file missing: {IMAGE_POLICY_PATH}")
    data = json.loads(IMAGE_POLICY_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("services"), dict):
        raise ValueError(f"Invalid image policy format: {IMAGE_POLICY_PATH}")
    return data


def get_service_policy(service: str) -> dict[str, Any]:
    key = service.strip().lower()
    policy = load_policy()
    svcs = policy["services"]
    if key not in svcs:
        avail = ", ".join(sorted(svcs))
        raise ValueError(f"Unknown service '{service}' in image policy. Allowed: {avail}")
    return dict(svcs[key])


def default_image_for(service: str) -> tuple[str, str]:
    pol = get_service_policy(service)
    tag = str(pol["default_tag"])
    img = str(pol["image"])
    return tag, f"{img}:{tag}"


def validate_tag(service: str, tag: str) -> str:
    """Strictly validate a TAG ONLY (never full image references) against image-policy.json."""
    raw = (tag or "").strip()
    if not raw:
        raise ValueError(f"Empty tag for service '{service}'.")
    for bad in _FORBIDDEN_TAG_SUBSTR:
        if bad in raw:
            raise ValueError(
                f"Invalid tag '{raw}' for service '{service}': pass a tag only (characters like '/', ':', '@', '..' are forbidden)."
            )
    pol = get_service_policy(service)
    deny = {str(x).lower() for x in (pol.get("deny_tags") or [])}
    if raw.lower() in deny:
        raise ValueError(f"Tag '{raw}' is disallowed by policy for service '{service}'. Use a pinned version tag.")
    pat = str(pol.get("tag_regex") or r"^[a-zA-Z0-9._-]+$")
    if not re.fullmatch(pat, raw):
        raise ValueError(
            f"Tag '{raw}' does not match policy pattern for service '{service}' (expected regex: {pat})."
        )
    return f"{pol['image']}:{raw}"


def cache_path_for(service: str) -> Path:
    return CACHE_DIR / f"{service.strip().lower()}.json"


def read_cached_tags_fast(service: str) -> list[str]:
    """Read cached tag names locally without HTTP or Docker calls (safe for `dev __complete`)."""
    cp = cache_path_for(service)
    if not cp.is_file():
        return []
    try:
        data = json.loads(cp.read_text(encoding="utf-8"))
        tags = data.get("tags") or []
        return [str(t["name"] if isinstance(t, dict) else t) for t in tags if t]
    except Exception:
        return []


def _parse_iso_ts(ts: str) -> float | None:
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def _write_cache_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def _fetch_hub_tags(repository: str, tag_regex: str, deny_tags: set[str], arch: str) -> list[dict[str, str]]:
    url = f"https://hub.docker.com/v2/repositories/{repository}/tags/?page_size=100&ordering=last_updated"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "dockerlab-cli/1.9",
            "Accept-Encoding": "gzip",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
        if (resp.headers.get("Content-Encoding") or "").lower() == "gzip":
            raw = gzip.decompress(raw)
        data = json.loads(raw.decode("utf-8"))
    pat = re.compile(tag_regex)
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in data.get("results") or []:
        name = str(item.get("name") or "")
        if not name or name in seen or name.lower() in deny_tags:
            continue
        if not pat.fullmatch(name):
            continue
        imgs = item.get("images")
        if isinstance(imgs, list) and imgs and arch:
            if not any(str(im.get("architecture") or "").lower() == arch.lower() for im in imgs):
                continue
        seen.add(name)
        out.append({"name": name, "last_updated": str(item.get("last_updated") or "")[:10]})
    return out


def fetch_service_tags(service: str, *, refresh: bool = False) -> dict[str, Any]:
    """Return filtered tags from 24h cache or Docker Hub (falls back to stale cache on network error)."""
    key = service.strip().lower()
    policy = load_policy()
    pol = get_service_policy(key)
    ttl = int(policy.get("cache_ttl_seconds") or DEFAULT_TTL_SECONDS)
    cp = cache_path_for(key)

    cached: dict[str, Any] | None = None
    age_s: float | None = None
    if cp.is_file():
        try:
            cached = json.loads(cp.read_text(encoding="utf-8"))
            ts = _parse_iso_ts(str(cached.get("fetched_at") or ""))
            if ts is not None:
                age_s = max(0.0, time.time() - ts)
        except Exception:
            cached = None

    if cached and not refresh and age_s is not None and age_s < ttl:
        return {
            "service": key,
            "repository": pol["repository"],
            "default_tag": pol["default_tag"],
            "fetched_at": cached.get("fetched_at"),
            "from_cache": True,
            "stale": False,
            "age_seconds": int(age_s),
            "tags": cached.get("tags") or [],
        }

    deny = {str(x).lower() for x in (pol.get("deny_tags") or [])}
    try:
        tags = _fetch_hub_tags(
            str(pol["repository"]),
            str(pol.get("tag_regex") or r"^[a-zA-Z0-9._-]+$"),
            deny,
            str(pol.get("arch") or "amd64"),
        )
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        payload = {
            "service": key,
            "repository": pol["repository"],
            "fetched_at": now_iso,
            "tags": tags,
        }
        _write_cache_atomic(cp, payload)
        return {
            "service": key,
            "repository": pol["repository"],
            "default_tag": pol["default_tag"],
            "fetched_at": now_iso,
            "from_cache": False,
            "stale": False,
            "age_seconds": 0,
            "tags": tags,
        }
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        if cached:
            return {
                "service": key,
                "repository": pol["repository"],
                "default_tag": pol["default_tag"],
                "fetched_at": cached.get("fetched_at"),
                "from_cache": True,
                "stale": True,
                "warning": f"Docker Hub unreachable ({exc}); showing stale cached tags.",
                "age_seconds": int(age_s) if age_s is not None else -1,
                "tags": cached.get("tags") or [],
            }
        raise RuntimeError(f"Failed to fetch tags for '{key}' from Docker Hub and no local cache exists: {exc}")


# ---------------- Local DB Helpers (shared default & PG <=17 / >=18 mount path) ----------------

def shared_db_default_tag(engine: str) -> str:
    """Return the pinned default tag of a shared DB service from infrastructure/services.json."""
    key = (engine or "").strip().lower()
    if INFRA_SERVICES_JSON.is_file():
        try:
            meta = json.loads(INFRA_SERVICES_JSON.read_text(encoding="utf-8"))
            img = str(((meta.get("services") or {}).get(key) or {}).get("image") or "")
            if ":" in img:
                return img.split(":", 1)[1].strip()
        except Exception:
            pass
    tag, _ = default_image_for(key)
    return tag


def db_volume_mount_path(engine: str, tag: str = "") -> str:
    """Return canonical data mount path for MariaDB or PostgreSQL (<=17 vs >=18)."""
    eng = (engine or "").strip().lower()
    if eng == "mariadb":
        return "/var/lib/mysql"
    if eng == "postgres":
        m = re.match(r"^(\d+)", (tag or "").strip())
        if m and int(m.group(1)) >= 18:
            return "/var/lib/postgresql"
        return "/var/lib/postgresql/data"
    raise ValueError(f"Unsupported database engine for volume mount: '{engine}'")


def local_db_volume_name(project_name: str) -> str:
    """Generate a safe Docker volume name using only [a-z0-9_] for per-project local DB."""
    safe = re.sub(r"[^a-z0-9]", "_", (project_name or "").lower()).strip("_")
    safe = re.sub(r"_+", "_", safe)
    if not safe:
        raise ValueError(f"Cannot derive safe local-db volume name from '{project_name}'.")
    return f"{VOLUME_PREFIX}{safe}_db_data"


# ---------------- Image Reference Counting (for `dev clean`) ----------------

_COMPOSE_IMG_RE = re.compile(r"(?m)^\s*image:\s*['\"]?([^\s'\"#]+)['\"]?")
_VAR_DEFAULT_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def _expand_compose_image_expr(expr: str, env_vals: dict[str, str]) -> str:
    def _sub(match: re.Match[str]) -> str:
        k = match.group(1)
        default = match.group(2) if match.group(2) is not None else ""
        return env_vals.get(k) or default
    expanded = _VAR_DEFAULT_RE.sub(_sub, expr.strip())
    if "$" in expanded or not expanded or ":" not in expanded:
        return ""
    return expanded


def protected_base_images(installed_images: list[str] | None = None) -> set[str]:
    """Return images considered shared DockerLab base images (never removed as unused custom tags)."""
    base: set[str] = {
        "dockerlab/nginx:stable",
        "dockerlab/apache:stable",
    }
    # Protect all dockerlab/php:* shared runtime tags
    for img in installed_images or []:
        if img.startswith("dockerlab/php:"):
            base.add(img)

    # All shared infrastructure service images
    if INFRA_SERVICES_JSON.is_file():
        try:
            meta = json.loads(INFRA_SERVICES_JSON.read_text(encoding="utf-8"))
            for svc in (meta.get("services") or {}).values():
                if isinstance(svc, dict) and svc.get("image"):
                    base.add(str(svc["image"]).strip())
        except Exception:
            pass

    # All default_tag images from image-policy.json
    try:
        pol = load_policy()
        for svc in (pol.get("services") or {}).values():
            if isinstance(svc, dict) and svc.get("image") and svc.get("default_tag"):
                base.add(f"{svc['image']}:{svc['default_tag']}")
    except Exception:
        pass

    # Default images declared inside adapter templates
    tdir = get_templates_dir() if get_templates_dir().is_dir() else DEFAULT_TEMPLATES_DIR
    if tdir.is_dir():
        for child in tdir.iterdir():
            manifest = child / "adapter.json"
            if child.is_dir() and manifest.is_file():
                try:
                    adp = json.loads(manifest.read_text(encoding="utf-8"))
                    rt = adp.get("default_runtime") or {}
                    if rt.get("image"):
                        base.add(str(rt["image"]).strip())
                    for vdef in adp.get("shared_cache_volumes") or []:
                        if isinstance(vdef, dict) and vdef.get("image"):
                            base.add(str(vdef["image"]).strip())
                except Exception:
                    pass
            comp = child / "compose.yml"
            if child.is_dir() and comp.is_file():
                try:
                    for m in _COMPOSE_IMG_RE.finditer(comp.read_text(encoding="utf-8", errors="ignore")):
                        img = _expand_compose_image_expr(m.group(1), {})
                        if img:
                            base.add(img)
                except Exception:
                    pass
    return base


def _collect_single_project_images(entry: dict[str, Any], proj_path: Path) -> set[str]:
    imgs: set[str] = set()
    env = read_env_file(proj_path / ".env")
    cfg_path = proj_path / "dockerlab.yml"
    raw = load_yaml(cfg_path)

    # Webserver explicit tag from dockerlab.yml / .env
    ws_raw = raw.get("webserver")
    if isinstance(ws_raw, dict):
        ws_type = str(ws_raw.get("type") or "").strip().lower()
        ws_tag = str(ws_raw.get("tag") or "").strip()
        if ws_type in ("nginx", "apache") and ws_tag:
            repo = "nginx" if ws_type == "nginx" else "httpd"
            imgs.add(f"{repo}:{ws_tag}")
    for ek in ("WEB_IMAGE_NGINX", "WEB_IMAGE_APACHE", "LOCAL_DB_IMAGE"):
        if env.get(ek):
            imgs.add(env[ek].strip())

    # Local DB explicit version from dockerlab.yml
    db_cfg = raw.get("database") if isinstance(raw.get("database"), dict) else {}
    db_engine = str(db_cfg.get("engine") or "").strip().lower()
    db_mode = str(db_cfg.get("mode") or "").strip().lower()
    db_ver = str(db_cfg.get("version") or "").strip()
    if db_mode == "local" and db_engine in ("mariadb", "postgres") and db_ver:
        imgs.add(f"{db_engine}:{db_ver}")

    # PHP runtime version
    rt_php = (raw.get("runtimes") or {}).get("php") if isinstance(raw.get("runtimes"), dict) else None
    if not isinstance(rt_php, dict) and isinstance(raw.get("php"), dict):
        rt_php = raw["php"]
    if isinstance(rt_php, dict) and rt_php.get("version"):
        imgs.add(f"dockerlab/php:{str(rt_php['version']).strip()}")

    # Parse compose.yml (+ COMPOSE_FILE overlays if present) with project .env
    compose_files: list[Path] = []
    cf_env = env.get("COMPOSE_FILE") or ""
    if cf_env:
        sep = env.get("COMPOSE_PATH_SEPARATOR") or ":"
        for part in cf_env.split(sep):
            p_raw = part.strip().replace("${DOCKERLAB_HOME}", str(DOCKERLAB_ROOT))
            if not p_raw:
                continue
            p_obj = Path(p_raw)
            compose_files.append(p_obj if p_obj.is_absolute() else (proj_path / p_obj))
    else:
        compose_files.append(proj_path / "compose.yml")

    for cf in compose_files:
        if cf.is_file():
            try:
                for m in _COMPOSE_IMG_RE.finditer(cf.read_text(encoding="utf-8", errors="ignore")):
                    img = _expand_compose_image_expr(m.group(1), env)
                    if img:
                        imgs.add(img)
            except Exception:
                pass
    return imgs


def collect_image_references(projects: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Scan ALL registered projects (running, stopped, configured, archived) for image refs.

    Sets `fail_safe=True` whenever any project's dockerlab.yml is missing or unreadable so
    callers refuse to delete custom images blindly.
    """
    refs: dict[str, list[dict[str, str]]] = {}
    unreadable: list[dict[str, str]] = []
    for pname in sorted(projects):
        entry = projects[pname]
        state = str(entry.get("state") or "unknown")
        proj_path = Path(str(entry.get("path") or ""))
        cfg_path = proj_path / "dockerlab.yml"
        if not proj_path.is_dir() or not cfg_path.is_file():
            unreadable.append({"project": pname, "state": state, "reason": f"missing {cfg_path}"})
            continue
        try:
            proj_imgs = _collect_single_project_images(entry, proj_path)
        except Exception as exc:
            unreadable.append({"project": pname, "state": state, "reason": str(exc)})
            continue
        for img in sorted(proj_imgs):
            refs.setdefault(img, []).append({"project": pname, "state": state})
    return {
        "references": refs,
        "unreadable_projects": unreadable,
        "fail_safe": bool(unreadable),
    }
