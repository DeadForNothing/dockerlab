#!/usr/bin/env python3
"""
DockerLab Read-Only Docker Inspector MCP Server (stdio JSON-RPC 2.0).

Design principles:
- Strictly READ-ONLY: zero mutating, exec, or destructive tools exist.
- Zero external dependencies (Python stdlib only).
- Safe subprocess execution: shell=False, strict target validation (blocks flag injection).
- Single source of truth for inspecting containers, images, volumes, networks,
  logs, stats, Compose stacks, and disk usage without exposing docker.sock to
  third-party containers.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from typing import Any, Callable, Dict, List

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {
    "name": "dockerlab-docker-ro",
    "version": "1.0.0",
}

TARGET_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:/@-]{0,127}$")
FILTER_RE = re.compile(r"^[a-zA-Z0-9_.:/=-]{1,128}$")


def _validate_target(value: Any, label: str = "target") -> str:
    if not isinstance(value, str) or not TARGET_RE.fullmatch(value):
        raise ValueError(f"Invalid {label}: {value!r}")
    return value


def _run_docker(args: List[str], timeout: int = 20) -> str:
    cmd = ["docker", *args]
    res = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        shell=False,
    )
    if res.returncode != 0:
        err = res.stderr.strip() or f"docker exited with code {res.returncode}"
        raise RuntimeError(err)
    return res.stdout


def _parse_json_lines(raw: str) -> List[Any]:
    items: List[Any] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError:
            items.append({"raw": line})
    return items


def tool_list_containers(arguments: Dict[str, Any]) -> Any:
    include_all = bool(arguments.get("all", True))
    args = ["ps", "--format", "{{json .}}"]
    if include_all:
        args.insert(1, "-a")
    return {"containers": _parse_json_lines(_run_docker(args))}


def tool_list_images(arguments: Dict[str, Any]) -> Any:
    args = ["images", "--format", "{{json .}}"]
    flt = arguments.get("filter")
    if flt is not None and str(flt).strip():
        f_str = str(flt).strip()
        if not FILTER_RE.fullmatch(f_str):
            raise ValueError(f"Invalid filter expression: {f_str!r}")
        args.extend(["--filter", f_str])
    repo = arguments.get("repository")
    if repo is not None and str(repo).strip():
        args.append(_validate_target(str(repo).strip(), "repository"))
    return {"images": _parse_json_lines(_run_docker(args))}


def tool_list_volumes(arguments: Dict[str, Any]) -> Any:
    items = _parse_json_lines(_run_docker(["volume", "ls", "--format", "{{json .}}"]))
    if bool(arguments.get("include_details", False)):
        detailed = []
        for item in items:
            name = item.get("Name") if isinstance(item, dict) else None
            if name and TARGET_RE.fullmatch(name):
                try:
                    info = json.loads(_run_docker(["volume", "inspect", name]))
                    detailed.append(info[0] if info else item)
                except Exception:
                    detailed.append(item)
            else:
                detailed.append(item)
        return {"volumes": detailed}
    return {"volumes": items}


def tool_list_networks(_arguments: Dict[str, Any]) -> Any:
    return {"networks": _parse_json_lines(_run_docker(["network", "ls", "--format", "{{json .}}"]))}


def tool_inspect(arguments: Dict[str, Any]) -> Any:
    target = _validate_target(arguments.get("target"), "target")
    kind = str(arguments.get("kind", "auto")).strip().lower()
    if kind == "auto":
        cmd = ["inspect", target]
    elif kind in ("container", "image", "volume", "network"):
        cmd = [kind, "inspect", target]
    else:
        raise ValueError(f"Unsupported inspect kind: {kind!r}")
    return {"result": json.loads(_run_docker(cmd))}


def tool_container_logs(arguments: Dict[str, Any]) -> Any:
    container = _validate_target(arguments.get("container"), "container")
    tail = arguments.get("tail", 100)
    try:
        tail_int = max(1, min(500, int(tail)))
    except (TypeError, ValueError):
        raise ValueError(f"Invalid tail value: {tail!r}")
    cmd = ["logs", "--tail", str(tail_int), container]
    res = subprocess.run(
        ["docker", *cmd],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        shell=False,
    )
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"docker logs exited with code {res.returncode}")
    combined = res.stdout + (("\n--- stderr ---\n" + res.stderr) if res.stderr.strip() else "")
    return {"container": container, "tail": tail_int, "logs": combined}


def tool_stats(_arguments: Dict[str, Any]) -> Any:
    return {"stats": _parse_json_lines(_run_docker(["stats", "--no-stream", "--format", "{{json .}}"], timeout=30))}


def tool_compose_status(_arguments: Dict[str, Any]) -> Any:
    raw = _run_docker(["compose", "ls", "--all", "--format", "json"])
    raw = raw.strip()
    if not raw:
        return {"projects": []}
    try:
        return {"projects": json.loads(raw)}
    except json.JSONDecodeError:
        return {"projects": _parse_json_lines(raw)}


def tool_system_df(_arguments: Dict[str, Any]) -> Any:
    return {"disk_usage": _parse_json_lines(_run_docker(["system", "df", "--format", "{{json .}}"]))}


TOOLS: List[Dict[str, Any]] = [
    {
        "name": "docker_list_containers",
        "description": "Read-only: list Docker containers (running and stopped by default).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "all": {"type": "boolean", "default": True, "description": "Include stopped containers."}
            },
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "docker_list_images",
        "description": "Read-only: list Docker images, optionally filtered by label or repository.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repository": {"type": "string", "description": "Optional repository filter (e.g. dockerlab/php)."},
                "filter": {"type": "string", "description": "Optional Docker filter (e.g. label=org.dockerlab.managed=true)."},
            },
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "docker_list_volumes",
        "description": "Read-only: list Docker volumes (never modifies or deletes volumes).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_details": {"type": "boolean", "default": False, "description": "Include inspect metadata for each volume."}
            },
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "docker_list_networks",
        "description": "Read-only: list Docker networks.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "docker_inspect",
        "description": "Read-only: inspect a Docker container, image, volume, or network by name/ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Container, image, volume, or network name/ID."},
                "kind": {"type": "string", "enum": ["auto", "container", "image", "volume", "network"], "default": "auto"},
            },
            "required": ["target"],
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "docker_container_logs",
        "description": "Read-only: fetch recent logs from a Docker container (max 500 lines).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "container": {"type": "string", "description": "Container name or ID."},
                "tail": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100},
            },
            "required": ["container"],
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "docker_stats",
        "description": "Read-only: snapshot CPU, memory, and I/O stats for running containers.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "docker_compose_status",
        "description": "Read-only: list Docker Compose projects and their status.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "docker_system_df",
        "description": "Read-only: show Docker disk usage summary (images, containers, volumes, build cache).",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
]

HANDLERS: Dict[str, Callable[[Dict[str, Any]], Any]] = {
    "docker_list_containers": tool_list_containers,
    "docker_list_images": tool_list_images,
    "docker_list_volumes": tool_list_volumes,
    "docker_list_networks": tool_list_networks,
    "docker_inspect": tool_inspect,
    "docker_container_logs": tool_container_logs,
    "docker_stats": tool_stats,
    "docker_compose_status": tool_compose_status,
    "docker_system_df": tool_system_df,
}


def _send(msg: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _handle_request(req: Dict[str, Any]) -> None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return

    if method == "initialize":
        _send(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": SERVER_INFO,
                },
            }
        )
        return

    if method == "ping":
        _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
        return

    if method == "tools/list":
        _send({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
        return

    if method == "tools/call":
        name = params.get("name", "")
        arguments = params.get("arguments") or {}
        handler = HANDLERS.get(name)
        if handler is None:
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": True,
                        "content": [
                            {
                                "type": "text",
                                "text": f"Tool '{name}' is not available. This server is strictly read-only.",
                            }
                        ],
                    },
                }
            )
            return
        try:
            payload = handler(arguments)
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": False,
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(payload, indent=2, ensure_ascii=False),
                            }
                        ],
                    },
                }
            )
        except Exception as exc:
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": True,
                        "content": [{"type": "text", "text": f"Error: {exc}"}],
                    },
                }
            )
        return

    if req_id is not None:
        _send(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        )


def main() -> int:
    for line in sys.stdin:
        line = line.lstrip("\ufeff").strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
            )
            continue
        _handle_request(req)
    return 0


if __name__ == "__main__":
    sys.exit(main())
