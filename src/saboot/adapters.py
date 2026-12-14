"""Agent adapters: make Saboot run automatically at the end of an agent session.

`saboot init --adapter claude-code` writes a Stop hook: when Claude Code
tries to finish, Saboot checks the repo; on FAIL the hook exits 2, which
blocks the stop and feeds the findings back to the agent to fix. On
PASS/WARN it writes the evidence bundle and lets the session end.

Codex / Cursor / Gemini CLI read instruction files (AGENTS.md etc.), so
their adapter is a ready-to-paste rule block — honest about being an
instruction, not an enforced hook.
"""
from __future__ import annotations

import json
from pathlib import Path

HOOK_SCRIPT = '''#!/usr/bin/env python3
"""Saboot Stop hook for Claude Code. FAIL blocks the stop (exit 2)."""
import json
import subprocess
import sys

# Proof commands to run before the agent may claim "done". Edit freely.
PROOF_COMMANDS = ["python3 -m pytest -q"]


def main() -> int:
    payload = {}
    try:
        payload = json.load(sys.stdin)
    except Exception:
        pass
    if payload.get("stop_hook_active"):
        return 0  # already blocked once; never loop forever
    cmd = ["saboot", "check", ".", "--fail-on", "fail"]
    for proof in PROOF_COMMANDS:
        cmd += ["--run", proof]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("Saboot verdict FAIL — fix these before finishing:\\n"
              + result.stdout, file=sys.stderr)
        return 2
    print(result.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

RULE_BLOCK = """## Saboot proof rule

Before claiming any task is done, run:

```bash
saboot check . --run "<your test command>"
```

Paste the Markdown report (verdict + receipt) in your final message or PR
description. If the verdict is FAIL, fix the findings and re-run — do not
report "done" on a FAIL. Evidence must come from Saboot running the
checks itself, never from your own summary.
"""


def init_claude_code(root: Path) -> list[Path]:
    """Write hook script + merge Stop hook into .claude/settings.json."""
    hook = root / ".claude" / "hooks" / "saboot_stop.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(HOOK_SCRIPT)
    hook.chmod(0o755)

    settings_path = root / ".claude" / "settings.json"
    settings = {}
    if settings_path.exists():
        try:
            settings = json.loads(settings_path.read_text())
        except json.JSONDecodeError:
            settings = {}
    stop_hooks = settings.setdefault("hooks", {}).setdefault("Stop", [])
    entry = {"hooks": [{"type": "command",
                        "command": "python3 .claude/hooks/saboot_stop.py"}]}
    if entry not in stop_hooks:
        stop_hooks.append(entry)
    settings_path.write_text(json.dumps(settings, indent=2) + "\n")
    return [hook, settings_path]


def rule_block(adapter: str) -> str:
    target = {"codex": "AGENTS.md", "cursor": ".cursor/rules/saboot.mdc",
              "gemini": "GEMINI.md"}.get(adapter, "AGENTS.md")
    return f"# Paste into {target}\n\n{RULE_BLOCK}"
