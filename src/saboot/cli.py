"""Saboot CLI: `saboot check`, `saboot verify`. No account, no network, no telemetry."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .evidence import git_snapshot, make_receipt, run_command, verdict, verify_receipt
from .packages import check_imports
from .scan import scan
from .signing import generate_seed, public_key, sign, verify as ed_verify

from .license_check import check_license


def build_bundle(root: Path, commands: list[str],
                 sign_seed: bytes | None = None,
                 prev_receipt: str | None = None) -> dict:
    findings = scan(root) + check_imports(root) + check_license(root)
    results = [run_command(root, c) for c in commands]
    bundle = {
        "tool": "saboot",
        "version": __version__,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "git": git_snapshot(root),
        "findings": findings,
        "commands": results,
        "risk": verdict(findings, results),
    }
    if prev_receipt:
        bundle["prev_receipt_sha256"] = prev_receipt
    bundle = make_receipt(bundle)
    if sign_seed is not None:
        bundle["signature"] = {
            "algorithm": "ed25519",
            "public_key": public_key(sign_seed).hex(),
            "signed": "receipt_sha256",
            "value": sign(sign_seed, bundle["receipt_sha256"].encode()).hex(),
        }
    return bundle


def verify_bundle(bundle: dict) -> tuple[bool, str]:
    """Receipt hash + signature (if present). Chain link is reported."""
    if not verify_receipt({k: v for k, v in bundle.items()
                           if k != "signature"}):
        return False, "receipt INVALID — evidence was modified"
    parts = ["receipt OK"]
    sig = bundle.get("signature")
    if sig:
        ok = ed_verify(bytes.fromhex(sig["public_key"]),
                       bundle["receipt_sha256"].encode(),
                       bytes.fromhex(sig["value"]))
        if not ok:
            return False, "signature INVALID — receipt was not signed by this key"
        parts.append(f"signature OK (ed25519, key {sig['public_key'][:16]}…)")
    if bundle.get("prev_receipt_sha256"):
        parts.append(f"chained to prev receipt "
                     f"{bundle['prev_receipt_sha256'][:16]}…")
    return True, " · ".join(parts)


def render_markdown(bundle: dict) -> str:
    risk = bundle["risk"]
    lines = [
        f"## Saboot evidence — {risk['verdict']}",
        "",
        f"- Receipt: `{bundle['receipt_sha256'][:16]}…` (verify with `saboot verify`)",
        f"- Branch: `{bundle['git']['branch']}` · HEAD: `{(bundle['git']['head'] or '')[:12]}`",
        f"- Changed files: {len(bundle['git']['status'])}",
        f"- Findings: {len(bundle['findings'])}",
    ]
    for c in bundle["commands"]:
        mark = "✅" if c["exit_code"] == 0 else "❌"
        lines.append(f"- {mark} `{c['command']}` → exit {c['exit_code']} in {c['seconds']}s")
    if risk["reasons"]:
        lines += ["", "**Findings:**"] + [f"- {r}" for r in risk["reasons"]]
    lines += ["", "_Generated locally by Saboot. No code left this machine._"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="saboot", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    check = sub.add_parser("check", help="scan repo, run proof commands, write evidence")
    check.add_argument("path", nargs="?", default=".")
    check.add_argument("--run", action="append", default=[],
                       help="proof command, e.g. --run 'pytest -q' (repeatable)")
    check.add_argument("--out", default="saboot-evidence.json")
    check.add_argument("--md", default="saboot-report.md")
    check.add_argument("--json", action="store_true",
                       help="print only the evidence JSON to stdout (for CI)")
    check.add_argument("--fail-on", choices=["fail", "warn"], default="fail",
                       help="exit non-zero on WARN too (default: only FAIL)")
    check.add_argument("--sign-key", help="hex seed file from `saboot keygen`")
    check.add_argument("--prev", help="previous evidence JSON to chain to")
    check.add_argument("--no-write", action="store_true",
                       help="do not write evidence/report files")

    verify = sub.add_parser("verify", help="verify receipt hash + signature")
    verify.add_argument("file")

    keygen = sub.add_parser("keygen", help="create a local Ed25519 signing key")
    keygen.add_argument("--out", default="saboot-signing-key.hex")

    init = sub.add_parser("init", help="install an agent adapter")
    init.add_argument("--adapter", required=True,
                      choices=["claude-code", "codex", "cursor", "gemini"])
    init.add_argument("path", nargs="?", default=".")

    sub.add_parser("mcp", help="run as an MCP stdio server")

    args = parser.parse_args(argv)
    if args.cmd == "verify":
        try:
            bundle = json.loads(Path(args.file).read_text())
        except (OSError, json.JSONDecodeError) as e:
            print(f"cannot read evidence file: {e}", file=sys.stderr)
            return 2
        ok, detail = verify_bundle(bundle)
        print(detail)
        return 0 if ok else 1

    if args.cmd == "keygen":
        seed = generate_seed()
        out = Path(args.out)
        out.write_text(seed.hex() + "\n")
        out.chmod(0o600)
        print(f"signing key written to {out} (keep it private, never commit it)")
        print(f"public key: {public_key(seed).hex()}")
        return 0

    if args.cmd == "init":
        from .adapters import init_claude_code, rule_block
        if args.adapter == "claude-code":
            for f in init_claude_code(Path(args.path).resolve()):
                print(f"wrote {f}")
            print("Claude Code will now run Saboot before finishing; "
                  "FAIL blocks the stop.")
        else:
            print(rule_block(args.adapter))
        return 0

    if args.cmd == "mcp":
        from .mcp_server import serve
        return serve()

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    seed = None
    if args.sign_key:
        try:
            seed = bytes.fromhex(Path(args.sign_key).read_text().strip())
        except (OSError, ValueError) as e:
            print(f"cannot read signing key: {e}", file=sys.stderr)
            return 2
    prev = None
    if args.prev:
        try:
            prev = json.loads(Path(args.prev).read_text())["receipt_sha256"]
        except (OSError, json.JSONDecodeError, KeyError) as e:
            print(f"cannot read previous evidence: {e}", file=sys.stderr)
            return 2
    bundle = build_bundle(root, args.run, sign_seed=seed, prev_receipt=prev)
    if not args.no_write:
        for target, text in ((args.out, json.dumps(bundle, indent=2, ensure_ascii=False)),
                             (args.md, render_markdown(bundle))):
            t = Path(target)
            if t.parent != Path("."):
                t.parent.mkdir(parents=True, exist_ok=True)
            t.write_text(text)
    print(json.dumps(bundle, indent=2, ensure_ascii=False) if args.json
          else render_markdown(bundle))
    v = bundle["risk"]["verdict"]
    if v == "FAIL" or (args.fail_on == "warn" and v == "WARN"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
