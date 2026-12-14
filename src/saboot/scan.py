"""Static checks: secrets, risky patterns. Stdlib only, offline.

Findings never include the matched secret value — file, line and rule only,
so an evidence bundle is safe to paste into a public pull request.
"""
from __future__ import annotations

import re
from pathlib import Path

SECRET_PATTERNS = [
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9_]{30,}")),
    ("github-fine-grained-token", re.compile(r"github_pat_[A-Za-z0-9_]{40,}")),
    ("openai-key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("anthropic-key", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("stripe-live-key", re.compile(r"[sr]k_live_[A-Za-z0-9]{16,}")),
    ("slack-token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("slack-webhook", re.compile(r"https://hooks\.slack\.com/services/T[A-Za-z0-9/]+")),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("npm-token", re.compile(r"npm_[A-Za-z0-9]{36}")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("generic-secret", re.compile(r"(?i)(?:api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{12,}['\"]")),
]
RISKY_PATTERNS = [
    ("shell-true", re.compile(r"shell\s*=\s*True")),
    ("eval-exec", re.compile(r"\b(?:eval|exec)\s*\(")),
    ("curl-pipe-shell", re.compile(r"(?:curl|wget)[^|\n]*\|\s*(?:sh|bash)")),
    ("tls-verify-off", re.compile(r"verify\s*=\s*False")),
    ("pickle-loads", re.compile(r"\bpickle\.loads?\s*\(")),
    ("yaml-unsafe-load", re.compile(r"yaml\.load\s*\((?![^)]*SafeLoader)")),
    ("sql-string-format", re.compile(r"(?i)(?:execute|executemany)\s*\(\s*(?:f['\"]|['\"][^'\"]*['\"]\s*%|['\"][^'\"]*['\"]\s*\+)")),
    ("chmod-777", re.compile(r"chmod\s+(?:-R\s+)?0?777\b")),
    ("debug-true", re.compile(r"(?i)\bDEBUG\s*=\s*True\b")),
]
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist",
             "build", ".tox", ".mypy_cache", ".pytest_cache"}
TEXT_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".rb",
                 ".sh", ".yml", ".yaml", ".toml", ".json", ".md", ".txt", ".env",
                 ".cfg", ".ini", ".php", ".cs", ".swift", ".kt"}

# Obvious placeholders are documentation, not leaks.
_PLACEHOLDER = re.compile(
    r"(?i)example|placeholder|your[_-]|xxxx|changeme|dummy|fake|sample|"
    r"<[^>]+>|\$\{|os\.environ|getenv|process\.env")


def iter_text_files(root: Path):
    for p in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file() and (p.suffix in TEXT_SUFFIXES or p.name.startswith(".env")):
            if p.stat().st_size <= 1_000_000:
                yield p


def scan(root: Path) -> list[dict]:
    findings = []
    for path in iter_text_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = str(path.relative_to(root))
        for lineno, line in enumerate(text.splitlines(), 1):
            if "saboot: ignore" in line:
                continue
            for name, pat in SECRET_PATTERNS:
                if pat.search(line) and not _PLACEHOLDER.search(line):
                    findings.append({"kind": "secret", "rule": name, "file": rel,
                                     "line": lineno, "severity": "critical"})
            for name, pat in RISKY_PATTERNS:
                if pat.search(line):
                    findings.append({"kind": "risky", "rule": name, "file": rel,
                                     "line": lineno, "severity": "medium"})
    return findings
