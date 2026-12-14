import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from saboot.adapters import init_claude_code, rule_block
from saboot.cli import build_bundle, main, verify_bundle
from saboot.mcp_server import handle
from saboot.signing import public_key, sign, verify

# RFC 8032 TEST 1 vector — pins the pure-Python Ed25519 implementation.
SEED = bytes.fromhex(
    "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
PK = bytes.fromhex(
    "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
SIG = bytes.fromhex(
    "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
    "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")


def test_ed25519_rfc8032_vector():
    assert public_key(SEED) == PK
    assert sign(SEED, b"") == SIG
    assert verify(PK, b"", SIG)
    assert not verify(PK, b"tampered", SIG)


def test_signed_bundle_verifies_and_tamper_fails(tmp_path):
    (tmp_path / "app.py").write_text("print('hi')\n")
    bundle = build_bundle(tmp_path, [], sign_seed=SEED)
    ok, detail = verify_bundle(bundle)
    assert ok and "signature OK" in detail
    bundle["risk"]["verdict"] = "FAIL"
    assert not verify_bundle(bundle)[0]


def test_receipt_chain(tmp_path):
    (tmp_path / "app.py").write_text("x = 1\n")
    first = build_bundle(tmp_path, [])
    second = build_bundle(tmp_path, [], prev_receipt=first["receipt_sha256"])
    assert second["prev_receipt_sha256"] == first["receipt_sha256"]
    ok, detail = verify_bundle(second)
    assert ok and "chained" in detail


def test_keygen_and_signed_check_cli(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "app.py").write_text("x = 1\n")
    assert main(["keygen", "--out", "key.hex"]) == 0
    assert main(["check", ".", "--sign-key", "key.hex",
                 "--out", "ev.json", "--md", "r.md"]) == 0
    assert main(["verify", "ev.json"]) == 0
    bundle = json.loads((tmp_path / "ev.json").read_text())
    assert bundle["signature"]["algorithm"] == "ed25519"


def test_claude_code_adapter(tmp_path):
    files = init_claude_code(tmp_path)
    assert all(f.exists() for f in files)
    settings = json.loads((tmp_path / ".claude/settings.json").read_text())
    assert settings["hooks"]["Stop"]
    hook = (tmp_path / ".claude/hooks/saboot_stop.py").read_text()
    assert "return 2" in hook  # FAIL blocks the stop
    init_claude_code(tmp_path)  # idempotent, no duplicate hook entry
    settings = json.loads((tmp_path / ".claude/settings.json").read_text())
    assert len(settings["hooks"]["Stop"]) == 1


def test_rule_block_adapters():
    assert "AGENTS.md" in rule_block("codex")
    assert "saboot check" in rule_block("gemini")


def test_mcp_handshake_and_tools(tmp_path):
    (tmp_path / "app.py").write_text("import totally_real_package_xyz\n")
    init = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init["result"]["serverInfo"]["name"] == "saboot"
    tools = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert {t["name"] for t in tools["result"]["tools"]} == {
        "saboot_check", "saboot_verify"}
    call = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                   "params": {"name": "saboot_check",
                              "arguments": {"path": str(tmp_path)}}})
    assert "WARN" in call["result"]["content"][0]["text"]
    assert handle({"method": "notifications/initialized"}) is None
