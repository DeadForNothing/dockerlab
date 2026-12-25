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

from .config import INFRA_DIR

IMAGE_POLICY_PATH = INFRA_DIR / "image-policy.json"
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
