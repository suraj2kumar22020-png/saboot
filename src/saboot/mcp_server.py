"""MCP server mode (`saboot mcp`): agents request their own proof bundle.

Minimal stdio JSON-RPC implementation of the Model Context Protocol —
no dependencies. Tools: saboot_check (scan + proof commands + verdict +
receipt, optionally signed/chained) and saboot_verify (receipt hash,
signature and chain check). The agent asks; Saboot still collects the
evidence itself, so self-report never becomes proof.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import __version__

TOOLS = [
    {
        "name": "saboot_check",
        "description": "Run Saboot on a repo: secret/risk scan, hallucinated-"
                       "package check, proof commands with exit codes, "
                       "deterministic PASS/WARN/FAIL verdict, tamper-evident "
                       "receipt. Call before claiming a task is done.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "default": "."},
                "run": {"type": "array", "items": {"type": "string"},
                        "description": "proof commands, e.g. ['pytest -q']"},
            },
        },
    },
    {
        "name": "saboot_verify",
        "description": "Verify a Saboot evidence bundle: receipt hash, "
                       "Ed25519 signature and chain link if present.",
        "inputSchema": {
            "type": "object",
            "properties": {"file": {"type": "string"}},
            "required": ["file"],
        },
    },
]


def _call_tool(name: str, args: dict) -> dict:
    from .cli import build_bundle, render_markdown, verify_bundle

    if name == "saboot_check":
        root = Path(args.get("path", ".")).resolve()
        if not root.is_dir():
            return {"content": [{"type": "text",
                                 "text": f"not a directory: {root}"}],
                    "isError": True}
        bundle = build_bundle(root, list(args.get("run", [])))
        return {"content": [{"type": "text", "text": render_markdown(bundle)},
                            {"type": "text",
                             "text": json.dumps(bundle, ensure_ascii=False)}],
                "isError": bundle["risk"]["verdict"] == "FAIL"}
    if name == "saboot_verify":
        try:
            bundle = json.loads(Path(args["file"]).read_text())
        except (OSError, json.JSONDecodeError, KeyError) as e:
            return {"content": [{"type": "text", "text": f"cannot read: {e}"}],
                    "isError": True}
        ok, detail = verify_bundle(bundle)
        return {"content": [{"type": "text", "text": detail}],
                "isError": not ok}
    return {"content": [{"type": "text", "text": f"unknown tool: {name}"}],
            "isError": True}


def handle(request: dict) -> dict | None:
    method = request.get("method", "")
    rid = request.get("id")
    if method == "initialize":
        result = {"protocolVersion": "2024-11-05",
                  "capabilities": {"tools": {}},
                  "serverInfo": {"name": "saboot", "version": __version__}}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = request.get("params", {})
        result = _call_tool(params.get("name", ""), params.get("arguments", {}))
    elif method == "ping":
        result = {}
    elif rid is None:
        return None  # notification, no reply
    else:
        return {"jsonrpc": "2.0", "id": rid,
                "error": {"code": -32601, "message": f"unknown method {method}"}}
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def serve(stdin=None, stdout=None) -> int:
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(request)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
    return 0
