"""Offline hallucinated / undeclared package check (Python).

An AI agent loves inventing imports. This check is deliberately conservative:
it only flags a top-level import that is (a) not stdlib, (b) not a local
module in the repo, and (c) not declared in pyproject.toml / requirements*.txt
/ setup.cfg. It never touches the network, so it cannot prove a package
exists on PyPI — it proves the repo itself never declared it, which is the
claim a reviewer can act on.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from .scan import SKIP_DIRS

# Import name -> distribution name, for the common mismatches.
ALIASES = {
    "yaml": "pyyaml", "PIL": "pillow", "cv2": "opencv-python",
    "sklearn": "scikit-learn", "bs4": "beautifulsoup4",
    "dotenv": "python-dotenv", "jwt": "pyjwt", "Crypto": "pycryptodome",
    "dateutil": "python-dateutil", "attr": "attrs", "serial": "pyserial",
    "usb": "pyusb", "git": "gitpython", "fitz": "pymupdf",
}


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def declared_packages(root: Path) -> set[str]:
    declared: set[str] = set()
    for req in sorted(root.glob("requirements*.txt")) + sorted(root.glob("requirements/*.txt")):
        for line in req.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.split("#", 1)[0].strip()
            m = re.match(r"([A-Za-z0-9_.-]+)", line)
            if m and not line.startswith("-"):
                declared.add(_norm(m.group(1)))
    for name in ("pyproject.toml", "setup.cfg", "Pipfile"):
        f = root / name
        if f.is_file():
            text = f.read_text(encoding="utf-8", errors="ignore")
            # Dependency-looking quoted strings: "requests>=2", 'flask[async]'
            for m in re.finditer(r"""['"]([A-Za-z0-9_.-]+)(?:\[[^\]]*\])?\s*(?:[><=!~;]|['"])""", text):
                declared.add(_norm(m.group(1)))
    return declared


def _local_modules(root: Path) -> set[str]:
    names: set[str] = set()
    for p in root.rglob("*.py"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        names.add(p.stem)
        if p.name == "__init__.py":
            names.add(p.parent.name)
    for p in root.rglob("__init__.py"):
        if not any(part in SKIP_DIRS for part in p.parts):
            names.add(p.parent.name)
    # src-layout package dirs
    for base in (root, root / "src"):
        if base.is_dir():
            for child in base.iterdir():
                if child.is_dir() and (child / "__init__.py").is_file():
                    names.add(child.name)
    return names


def check_imports(root: Path) -> list[dict]:
    declared = declared_packages(root)
    local = _local_modules(root)
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    findings: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for path in sorted(root.rglob("*.py")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except (OSError, SyntaxError):
            continue
        rel = str(path.relative_to(root))
        for node in ast.walk(tree):
            mods: list[tuple[str, int]] = []
            if isinstance(node, ast.Import):
                mods = [(a.name.split(".")[0], node.lineno) for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [(node.module.split(".")[0], node.lineno)]
            for mod, lineno in mods:
                if mod in stdlib or mod in local:
                    continue
                dist = _norm(ALIASES.get(mod, mod))
                if dist in declared or _norm(mod) in declared:
                    continue
                key = (rel, mod)
                if key in seen:
                    continue
                seen.add(key)
                findings.append({
                    "kind": "undeclared-import", "rule": "undeclared-import",
                    "file": rel, "line": lineno, "severity": "medium",
                    "detail": f"imports '{mod}' but no dependency declares it "
                              f"(hallucinated package?)",
                })
    return findings
