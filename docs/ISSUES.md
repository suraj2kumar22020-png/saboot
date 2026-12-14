# तैयार Issues (repo बनते ही ये 12 डालने हैं)

हर issue: scope छोटा, test अनिवार्य, `good first issue` वाले नए contributor के लिए।

1. **[good first issue] Add Slack webhook secret pattern** — ✅ Loop 2 में हो गया, issue मत डालना — `scan.py` में
   pattern + true/false-positive test।
2. **[good first issue] Add Stripe live-key pattern** — ✅ Loop 2 में हो गया, issue मत डालना — वही ढाँचा।
3. **[good first issue] `--json` flag for CI** — ✅ Loop 2 में हो गया, issue मत डालना — report सिर्फ़ JSON stdout पर।
4. **[good first issue] Windows path handling test** — backslash paths पर scan।
5. **[enhancement] Hallucinated-package check (Python)** — ✅ Loop 2 में हो गया, issue मत डालना — imports vs
   requirements/pyproject; registry check opt-in, default offline।
6. **[enhancement] Hallucinated-package check (npm)** — package.json vs imports।
7. **[enhancement] GitHub Action PR comment** — `action.yml` बन गया (job summary); PR comment + badge बाकी।
8. **[enhancement] Diff-size risk** — बहुत बड़ा diff = score कटौती + वजह।
9. **[enhancement] License-file check** — repo में LICENSE न हो तो WARN।
10. **[adapter] Claude Code hook** — session end पर auto `saboot check`।
11. **[adapter] Codex / Cursor / Gemini CLI adapters** — हर एक अलग issue बनेगा।
12. **[security] Signed receipts (Ed25519)** — optional extra, key local only।
13. **[docs] 30-second demo GIF + examples/** — झूठा "Done" पकड़ने वाला demo।
14. **[enhancement] Receipt chaining** — पिछली receipt का hash अगली में।

Labels: `good first issue`, `enhancement`, `bug`, `rule`, `adapter`,
`security`, `docs`, `help wanted`.
