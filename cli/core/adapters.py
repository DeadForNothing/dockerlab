"""Pure data-driven adapter discovery and hook execution (zero hardcoded stack names)."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
from pathlib import Path
from typing import Any

from .config import get_templates_dir

ADAPTER_MANIFEST = "adapter.json"


def discover_adapters(templates_dir: Path | None = None) -> dict[str, dict[str, Any]]:
    base = templates_dir or get_templates_dir()
    adapters: dict[str, dict[str, Any]] = {}
    if not base.is_dir():
        return adapters
    for child in sorted(base.iterdir()):
        manifest_path = child / ADAPTER_MANIFEST
        if child.is_dir() and manifest_path.is_file():
            meta = json.loads(manifest_path.read_text(encoding="utf-8"))
            stack = meta.get("stack") or child.name
            meta["stack"] = stack
            meta["_dir"] = str(child)
            adapters[stack] = meta
    return adapters


def get_adapter(stack: str, templates_dir: Path | None = None) -> dict[str, Any]:
    adapters = discover_adapters(templates_dir)
    if stack not in adapters:
        avail = ", ".join(sorted(adapters)) or "(none)"
        raise ValueError(f"Unknown stack '{stack}'. Available adapters: {avail}")
    return adapters[stack]


def run_adapter_hook(
    adapter: dict[str, Any],
    hook_name: str,
    project_path: Path,
    extra_env: dict[str, str] | None = None,
    check: bool = True,
) -> int:
    hooks = adapter.get("hooks") or {}
    cmd_spec = hooks.get(hook_name)
    if not cmd_spec:
        return 0
    adapter_dir = Path(adapter["_dir"])
    parts = shlex.split(cmd_spec)
    script = adapter_dir / parts[0]
    if not script.is_file():
        raise FileNotFoundError(f"Hook script missing for '{adapter['stack']}.{hook_name}': {script}")
    cmd = [str(script), *parts[1:]]
    env = os.environ.copy()
    env["DL_STACK"] = str(adapter["stack"])
    env["DL_PROJECT_PATH"] = str(project_path)
    env["DL_ADAPTER_DIR"] = str(adapter_dir)
    if extra_env:
        env.update(extra_env)
    res = subprocess.run(cmd, cwd=str(project_path), env=env, check=False)
    if check and res.returncode != 0:
        raise RuntimeError(f"Hook '{hook_name}' for stack '{adapter['stack']}' exited with code {res.returncode}")
    return res.returncode
