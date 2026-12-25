"""Pure-Python Composer PHP version & ext-* compatibility checker (zero external dependencies)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_VER_RE = re.compile(r"^[vV]?(\d+)(?:\.(\d+))?(?:\.(\d+))?$")


def _parse_version_parts(raw: str) -> tuple[tuple[int, int, int], int] | None:
    """Return ((major, minor, patch), precision) or None if unparseable."""
    s = raw.strip()
    m = _VER_RE.fullmatch(s)
    if not m:
        return None
    maj = int(m.group(1))
    min_s = m.group(2)
    pat_s = m.group(3)
    if min_s is None:
        return (maj, 0, 0), 1
    if pat_s is None:
        return (maj, int(min_s), 0), 2
    return (maj, int(min_s), int(pat_s)), 3


def _strip_stability(token: str) -> str:
    return re.sub(r"@[a-zA-Z]+$", "", token.strip())


def _match_single(target: tuple[int, int, int], atom: str) -> bool:
    s = _strip_stability(atom)
    if not s or s == "*":
        return True

    # Wildcard: e.g. 8.*, 8.3.*, 8.3.x, 8.X
    if re.fullmatch(r"[vV]?[\dxX*]+(?:\.[\dxX*]+){0,2}", s) and any(ch in s.lower() for ch in ("x", "*")):
        parts = s.lstrip("vV").split(".")
        for i, p in enumerate(parts[:3]):
            if p.lower() in ("x", "*"):
                return True
            if target[i] != int(p):
                return False
        return True

    # Caret: ^1.2.3 (>=1.2.3 <2.0.0), ^0.3 (>=0.3.0 <0.4.0), ^0.0.3 (>=0.0.3 <0.0.4)
    if s.startswith("^"):
        parsed = _parse_version_parts(s[1:])
        if not parsed:
            return False
        low, _ = parsed
        if low[0] > 0:
            high = (low[0] + 1, 0, 0)
        elif low[1] > 0:
            high = (0, low[1] + 1, 0)
        else:
            high = (0, 0, low[2] + 1)
        return low <= target < high

    # Tilde: ~8.4 (>=8.4.0 <9.0.0), ~8.4.0 (>=8.4.0 <8.5.0), ~8 (>=8.0.0 <9.0.0)
    if s.startswith("~"):
        parsed = _parse_version_parts(s[1:])
        if not parsed:
            return False
        low, prec = parsed
        if prec <= 2:
            high = (low[0] + 1, 0, 0)
        else:
            high = (low[0], low[1] + 1, 0)
        return low <= target < high

    # Comparison operators
    for op in (">=", "<=", "!=", "<>", ">", "<", "==", "="):
        if s.startswith(op):
            rhs_raw = s[len(op):].strip()
            # Handle operator on wildcard (e.g. >=8.3.*) conservatively
            parsed = _parse_version_parts(rhs_raw)
            if not parsed:
                return False
            rhs, _ = parsed
            if op == ">=":
                return target >= rhs
            if op == "<=":
                return target <= rhs
            if op in ("!=", "<>"):
                return target != rhs
            if op == ">":
                return target > rhs
            if op == "<":
                return target < rhs
            return target == rhs

    # Plain exact version (e.g. 8.4 or 8.4.29)
    parsed = _parse_version_parts(s)
    if not parsed:
        return False
    rhs, prec = parsed
    if prec == 1:
        return target[0] == rhs[0]
    if prec == 2:
        return target[0] == rhs[0] and target[1] == rhs[1]
    return target == rhs


def _match_and_group(target: tuple[int, int, int], group: str) -> bool:
    # Support hyphen ranges: "8.2 - 8.4"
    g = group.strip()
    if " - " in g:
        parts = [p.strip() for p in g.split(" - ", 1)]
        p_lo = _parse_version_parts(parts[0])
        p_hi = _parse_version_parts(parts[1])
        if p_lo and p_hi:
            lo, _ = p_lo
            hi, prec = p_hi
            if prec == 1:
                return lo <= target < (hi[0] + 1, 0, 0)
            if prec == 2:
                return lo <= target < (hi[0], hi[1] + 1, 0)
            return lo <= target <= hi

    # Split comma or whitespace while keeping operator attached to operand (e.g. ">= 8.3" -> ">=8.3")
    g = re.sub(r"(>=|<=|!=|<>|==|>|<|=|\^|~)\s+", r"\1", g)
    tokens = [t.strip() for t in re.split(r"[\s,]+", g) if t.strip()]
    if not tokens:
        return True
    return all(_match_single(target, tok) for tok in tokens)


def matches_php_constraint(php_version: str, constraint: str) -> bool:
    """Return True if `php_version` (e.g. '8.5.14') satisfies Composer `constraint`."""
    parsed = _parse_version_parts(php_version.split("-", 1)[0])
    if not parsed:
        raise ValueError(f"Unparseable PHP version: '{php_version}'")
    target, _ = parsed
    raw = (constraint or "").strip()
    if not raw or raw == "*":
        return True
    or_groups = [grp.strip() for grp in re.split(r"\|\||\|", raw) if grp.strip()]
    return any(_match_and_group(target, grp) for grp in or_groups)


def _has_extension(ext_name: str, loaded_modules: set[str]) -> bool:
    key = ext_name.strip().lower()
    if key in loaded_modules:
        return True
    if key in ("opcache", "zend opcache", "zend-opcache"):
        return ("opcache" in loaded_modules) or ("zend opcache" in loaded_modules)
    return False


def check_composer_compatibility(
    composer_path: Path,
    target_php_version: str,
    loaded_modules: set[str],
) -> list[str]:
    """Check `src/composer.json` require.php and require.ext-* against target PHP image."""
    if not composer_path.is_file():
        return []
    try:
        data: dict[str, Any] = json.loads(composer_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"Could not parse {composer_path.name}: {exc}"]

    req = data.get("require")
    if not isinstance(req, dict):
        return []

    issues: list[str] = []
    php_req = req.get("php")
    if isinstance(php_req, str) and php_req.strip():
        if not matches_php_constraint(target_php_version, php_req):
            issues.append(f"composer.json requires php '{php_req}', but target image provides PHP {target_php_version}.")

    for pkg, ver in sorted(req.items()):
        if isinstance(pkg, str) and pkg.startswith("ext-"):
            ext_name = pkg[4:]
            if not _has_extension(ext_name, loaded_modules):
                issues.append(f"composer.json requires '{pkg}' ({ver}), which is missing from target PHP {target_php_version}.")
    return issues
