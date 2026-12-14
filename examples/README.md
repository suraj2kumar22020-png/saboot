# Example: catching a lying "Done ✅"

An agent claims the feature is finished. The repo actually contains a leaked
key, an invented import, and failing tests. Saboot says so, with receipts.

```bash
mkdir demo && cd demo
cat > app.py <<'EOF'
import totally_real_package_xyz  # invented by the agent
KEY = "sk-proj-1234567890abcdefghij"  # saboot: ignore (fake demo key; remove this marker to see it flagged)
EOF
saboot check . --run "python3 -c 'raise SystemExit(1)'"
echo "exit code: $?"   # 1 — FAIL
```

Expected verdict: **FAIL**, with independent reasons — the undeclared
import and the failed proof command (remove the `saboot: ignore` marker
and the leaked key becomes a third, critical, reason). None of them is the agent's
word; Saboot checked each one itself.

Then verify the bundle was not edited afterwards:

```bash
saboot verify saboot-evidence.json   # receipt OK
```
