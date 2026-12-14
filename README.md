# Saboot — proof, not promises, from your AI agent

Your AI coding agent says **"Done ✅"**. Saboot asks: **show me the proof.**

Saboot is a local-first evidence layer for AI coding agents (Claude Code, Codex,
Cursor, Gemini CLI, Copilot — any agent). Before you merge agent-written code,
one command produces a verifiable evidence bundle:

- **Git snapshot** — branch, HEAD, changed files, diff stat
- **Command proof** — your tests/build actually ran, with exit codes and timing
- **Secret & risk scan** — leaked keys (AWS/GitHub/OpenAI/Anthropic/Stripe/
  Slack/Google/npm/JWT…), risky patterns, TLS-off, offline; findings never
  include the secret value, so the report is safe to paste in public
- **Hallucinated-package check** — imports your repo never declared
  (offline; stdlib, local modules and declared deps pass)
- **Deterministic verdict** — PASS / WARN / FAIL with plain-language reasons (no opaque score)
- **Signed, chained receipts** — SHA-256 over the whole bundle plus an
  optional Ed25519 signature (`saboot keygen`, then `--sign-key`) and
  receipt chaining across sessions (`--prev last-evidence.json`). Edit the
  evidence and `saboot verify` catches it; the signature proves the receipt
  came from whoever holds the key (keys stay local, never committed)
- **Agent adapters** — `saboot init --adapter claude-code` installs a Stop
  hook: FAIL blocks the agent from finishing and feeds findings back.
  Codex/Cursor/Gemini adapters print a ready-to-paste proof rule
- **MCP server mode** — `saboot mcp` exposes `saboot_check` /
  `saboot_verify` so any MCP agent can request its own proof bundle
- **PR-ready report** — Markdown you can paste into a pull request

No account. No network. No telemetry. Your code never leaves your machine.

![Saboot catching a false Done](docs/assets/demo.gif)

## Quick start

```bash
pip install git+https://github.com/suraj2kumar22020-png/saboot.git
# (PyPI release pending — the name is not claimed yet, so pipx will not work)
saboot check . --run "pytest -q"
```

```text
## Saboot evidence — PASS
- Receipt: `9f2c…` (verify with `saboot verify`)
- Changed files: 3
- ✅ `pytest -q` → exit 0 in 4.21s
```

In CI, `--json` prints only the bundle and `--fail-on warn` goes red on
warnings too. As a GitHub Action:

```yaml
- uses: suraj2kumar22020-png/saboot@main
  with:
    run: "pytest -q"
```

Verify someone else's evidence:

```bash
saboot verify saboot-evidence.json
```

## Why

In 2026 most developers use AI agents daily, yet almost none fully trust the
output, and security/governance is the #1 pain point in AI deployment.
Memory tools and MCP firewalls are crowded; the missing layer is **proof**:
a standard, checkable record of what the agent actually did and verified.

## Roadmap

- [x] GitHub Action (`action.yml`) — evidence report in the job summary
- [x] Hallucinated-package check, Python (undeclared imports, offline)
- [ ] Hallucinated-package check, npm
- [ ] Screenshot/visual proof capture for UI changes
- [x] Signed receipts (Ed25519) and receipt chaining across sessions
- [x] Agent adapters: Claude Code Stop hook; Codex/Cursor/Gemini proof rules
- [x] MCP server mode so agents can request their own proof bundle

## Contributing

Issues labelled `good first issue` are real, scoped, and mentored.
See [CONTRIBUTING.md](CONTRIBUTING.md). Every merged contributor is thanked
by name in the release notes.

## Contributors

Saboot exists thanks to everyone who contributes code, rules, and ideas:

<a href="https://github.com/suraj2kumar22020-png/saboot/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=suraj2kumar22020-png/saboot" alt="contributors" />
</a>

## License

MIT
