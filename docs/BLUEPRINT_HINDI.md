# Saboot — Blueprint (14 Dec 2026)

## एक line
AI agent "Done ✅" बोले तो Saboot बोलेगा — **सबूत दिखाओ।**
Local-first proof layer: git snapshot + command proof + secret/risk scan +
deterministic PASS/WARN/FAIL verdict + tamper-evident receipt + PR-ready report. कोई account नहीं,
कोई network नहीं, code machine से बाहर नहीं।

## क्यों यही project (research सबूत)
- Security/governance AI deployment का #1 pain है (Theory Ventures AI in
  Practice 2026: 43% ने 6–7/7 दिया, अगले pain से दोगुना)।
- Developers AI code रोज़ use करते हैं पर भरोसा नहीं करते (Sonar 2026: 96%
  पूरा भरोसा नहीं) — trust gap ही असली बाज़ार है।
- MCP standard बन चुका है (57% teams), इसलिए agent-agnostic tool सबके काम का।
- Crowded रास्ते छोड़े: agent memory (claude-mem ~122k★, context-mode ~39k★),
  MCP firewall (mcp-firewall, pipelock, AgentGate कई मौजूद), skills pack
  (ponytail/ECC/superpowers लाखों में) — वहाँ नया project दब जाएगा।
- Proof/verification layer अभी खाली है: firewall रोकता है, memory याद रखता
  है, पर "agent ने सच में क्या किया और क्या जाँचा" का standard सबूत कोई
  नहीं देता।

## ईमानदार सीमा
20,000★ या 2–3 लाख★ की guarantee कोई नहीं दे सकता — stars demand + timing
+ distribution से आते हैं। हमारा काम: सही दर्द, finishing के साथ v1, रोज़
maintainer मौजूदगी, और launch सही जगहों पर।

## Architecture (modular, stdlib-only core)
- `scan.py` — secret/risky patterns, `saboot: ignore` allowlist
- `evidence.py` — git snapshot, command runner, risk score, SHA-256 receipt
- `cli.py` — `check` / `verify`, Markdown report
- आगे: `adapters/` (Claude Code hooks, Codex, Cursor, Gemini CLI),
  `action/` (GitHub Action), `mcp/` (MCP server mode) — core से अलग,
  ताकि contributor एक हिस्सा उठाकर काम कर सके।

## 5 Loop योजना (हर loop पिछला दोगुना)
1. **Loop 1 (हो गया):** CLI check/verify, scan, receipt, report, 4 tests,
   dogfood PASS 100/100, contributor kit (templates, CI, SECURITY, CHANGELOG)।
2. **Loop 2 (हो गया, 14 Dec):** GitHub Action (`action.yml`, job summary);
   hallucinated-package check (Python, offline); 22 scan rules; `--json` /
   `--fail-on warn`; placeholder-secret false-positive fix; 11 tests पास;
   demo example (`examples/`) असली FAIL दिखाता है। बाकी: PR comment,
   npm check।
3. **Loop 3:** Agent adapters (Claude Code hook सबसे पहले) + signed receipts
   (Ed25519) + receipt chain।
4. **Loop 4:** MCP server mode — agent खुद अपना proof bundle माँगे; visual/
   screenshot proof UI changes के लिए।
5. **Loop 5:** Docs site, demo video/GIF, launch (HN, Reddit r/ClaudeAI,
   X, Product Hunt), awesome-list PRs, v1.0।

## Contributor engine
- 12 तैयार issues (`docs/ISSUES.md`) — good-first-issue से लेकर adapter तक,
  हर issue में scope + test की शर्त, ताकि नया contributor अटके नहीं।
- PR template में dogfood report अनिवार्य — यही project की पहचान बनेगी।
- Maintainer नियम: हर PR अपने tree पर test करके merge, contributor को नाम
  से धन्यवाद, release notes में नाम। Spam/engagement farming कभी नहीं।

## Launch से पहले checklist
- [ ] नाम की final जाँच (PyPI `saboot` उपलब्धता, GitHub repo नाम)
- [ ] README demo GIF (30 सेकंड: agent झूठा Done → Saboot पकड़ता है)
- [ ] PyPI publish + `pipx install saboot` असली test
- [ ] GitHub repo: topics, discussions, issue labels, branch protection
- [ ] पहला release v0.1.0 tag + release notes
