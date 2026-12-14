"""Evidence bundle: git snapshot, command proof, risk score, hash receipt."""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path


def _git(root: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(root), *args],
                           capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def git_snapshot(root: Path) -> dict:
    return {
        "branch": _git(root, "rev-parse", "--abbrev-ref", "HEAD") or None,
        "head": _git(root, "rev-parse", "HEAD") or None,
        "status": _git(root, "status", "--porcelain").splitlines(),
        "diff_stat": _git(root, "diff", "--stat"),
    }


def run_command(root: Path, command: str, timeout: int = 600) -> dict:
    started = time.time()
    try:
        # saboot: ignore-next-line (user-supplied proof command, by design)
        r = subprocess.run(command, shell=True, cwd=root, capture_output=True,  # saboot: ignore
                           text=True, timeout=timeout)
        return {"command": command, "exit_code": r.returncode,
                "seconds": round(time.time() - started, 2),
                "stdout_tail": r.stdout[-2000:], "stderr_tail": r.stderr[-2000:]}
    except subprocess.TimeoutExpired:
        return {"command": command, "exit_code": None, "seconds": timeout,
                "stdout_tail": "", "stderr_tail": "TIMEOUT"}


def verdict(findings: list[dict], commands: list[dict]) -> dict:
    """Deterministic verdict, no opaque 0-100 score (Council-10 fix, 14 Dec 2026).

    FAIL = critical finding or failed proof command.
    WARN = risky pattern found. PASS = everything checked was clean.
    Every claim is labelled: Saboot ran/scanned it itself (verified),
    never agent self-report.
    """
    reasons = []
    level = "PASS"
    for f in findings:
        if f["severity"] == "critical":
            level = "FAIL"
            reasons.append(f"critical {f['rule']} in {f['file']}:{f['line']}")
        elif f["severity"] == "medium":
            if level == "PASS":
                level = "WARN"
            detail = f" — {f['detail']}" if f.get("detail") else ""
            reasons.append(f"{f['rule']} in {f['file']}:{f['line']}{detail}")
    for c in commands:
        if c["exit_code"] != 0:
            level = "FAIL"
            reasons.append(f"command failed ({c['exit_code']}): {c['command']}")
    return {"verdict": level, "reasons": reasons,
            "evidence_source": "independently verified by Saboot (not agent self-report)"}


def make_receipt(bundle: dict) -> dict:
    canonical = json.dumps(bundle, sort_keys=True, ensure_ascii=False)
    bundle = dict(bundle)
    bundle["receipt_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
    return bundle


def verify_receipt(bundle: dict) -> bool:
    claimed = bundle.get("receipt_sha256")
    if not claimed:
        return False
    rest = {k: v for k, v in bundle.items() if k != "receipt_sha256"}
    canonical = json.dumps(rest, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest() == claimed
