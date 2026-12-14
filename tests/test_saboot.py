import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from saboot.cli import build_bundle, render_markdown
from saboot.evidence import verify_receipt
from saboot.packages import check_imports
from saboot.scan import scan


def test_clean_repo_passes(tmp_path):
    (tmp_path / "app.py").write_text("print('hello')\n")
    bundle = build_bundle(tmp_path, ["python3 -c \"print(1)\""])
    assert bundle["risk"]["verdict"] == "PASS"
    assert verify_receipt(bundle)
    assert "Saboot evidence" in render_markdown(bundle)


def test_secret_is_critical(tmp_path):
    fake = "AKIA" + "7QWERTYUIOPASDFG"
    (tmp_path / "config.py").write_text(f"KEY = '{fake}'\n")
    findings = scan(tmp_path)
    assert any(f["severity"] == "critical" for f in findings)
    bundle = build_bundle(tmp_path, [])
    assert bundle["risk"]["verdict"] == "FAIL"


def test_tampered_receipt_fails(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    bundle = build_bundle(tmp_path, [])
    bundle["risk"]["verdict"] = "FAIL"
    assert not verify_receipt(bundle)


def test_failed_command_fails_verdict(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    bundle = build_bundle(tmp_path, ["python3 -c \"raise SystemExit(3)\""])
    assert bundle["commands"][0]["exit_code"] == 3
    assert bundle["risk"]["verdict"] == "FAIL"


def test_placeholder_secret_is_not_a_leak(tmp_path):
    (tmp_path / "readme.md").write_text('api_key = "your-api-key-here-123456"\n')
    assert scan(tmp_path) == []


def test_stripe_and_slack_patterns(tmp_path):
    (tmp_path / "a.py").write_text("k = 'sk_live_" + "a" * 24 + "'\n")
    (tmp_path / "b.py").write_text("t = 'xoxb-" + "1" * 12 + "'\n")
    rules = {f["rule"] for f in scan(tmp_path)}
    assert {"stripe-live-key", "slack-token"} <= rules


def test_secret_value_never_in_finding(tmp_path):
    secret = "sk_live_" + "z" * 24
    (tmp_path / "a.py").write_text(f"k = '{secret}'\n")
    assert secret not in str(scan(tmp_path))


def test_undeclared_import_flagged(tmp_path):
    (tmp_path / "app.py").write_text("import totally_real_package_xyz\n")
    findings = check_imports(tmp_path)
    assert any(f["rule"] == "undeclared-import" for f in findings)


def test_declared_and_stdlib_imports_pass(tmp_path):
    (tmp_path / "app.py").write_text("import json\nimport requests\nimport yaml\n")
    (tmp_path / "requirements.txt").write_text("requests>=2\nPyYAML\n")
    assert check_imports(tmp_path) == []


def test_local_module_import_passes(tmp_path):
    (tmp_path / "app.py").write_text("import helper\n")
    (tmp_path / "helper.py").write_text("x = 1\n")
    assert check_imports(tmp_path) == []


def test_warn_verdict_for_undeclared_import(tmp_path):
    (tmp_path / "app.py").write_text("import totally_real_package_xyz\n")
    bundle = build_bundle(tmp_path, [])
    assert bundle["risk"]["verdict"] == "WARN"

def test_missing_license_warns(tmp_path):
    (tmp_path / "app.py").write_text("print('hello')\n")

    bundle = build_bundle(tmp_path, [])

    assert bundle["risk"]["verdict"] == "WARN"
    assert any(
        finding["rule"] == "missing-license"
        for finding in bundle["findings"]
    )

def test_existing_license_does_not_warn(tmp_path):
    (tmp_path / "app.py").write_text("print('hello')\n")
    (tmp_path / "LICENSE").write_text("MIT License\n")

    bundle = build_bundle(tmp_path, [])

    assert not any(
        finding["rule"] == "missing-license"
        for finding in bundle["findings"]
    )
def test_lowercase_license_does_not_warn(tmp_path):
    (tmp_path / "app.py").write_text("print('hello')\n")
    (tmp_path / "license").write_text("MIT License\n")

    bundle = build_bundle(tmp_path, [])

    assert not any(
        finding["rule"] == "missing-license"
        for finding in bundle["findings"]
    )
