# Changelog
## Unreleased
## 0.2.0 — Loop 3 (14 Dec 2026)
- Ed25519 signed receipts (pure Python, RFC 8032 vectors in tests),
  `saboot keygen`, `check --sign-key`, signature check in `verify`
- Receipt chaining across sessions (`check --prev`)
- Agent adapters: Claude Code Stop hook (`saboot init --adapter
  claude-code`, FAIL blocks finishing); Codex/Cursor/Gemini proof rules
- MCP server mode (`saboot mcp`): `saboot_check`, `saboot_verify`
- Demo GIF; 18 tests passing

## 0.1.0
- `saboot check`: git snapshot, secret/risk scan, command proof, deterministic verdict,
  tamper-evident SHA-256 receipt, Markdown PR report.
- `saboot verify`: receipt integrity check.
