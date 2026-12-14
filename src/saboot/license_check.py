from pathlib import Path


LICENSE_NAMES = {
    "license",
    "license.txt",
    "license.md",
    "licence",
    "licence.txt",
    "licence.md",
}


def check_license(root: Path) -> list[dict]:
    has_license = any(
        file.is_file() and file.name.lower() in LICENSE_NAMES
        for file in root.iterdir()
    )

    if has_license:
        return []

    return [{
        "kind": "missing-license",
        "rule": "missing-license",
        "file": "LICENSE",
        "line": 0,
        "severity": "medium",
        "detail": "Repository has no LICENSE file",
    }]
