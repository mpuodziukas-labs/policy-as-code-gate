"""gate.py --selftest runs the gate on one planted-pass and one planted-fail fixture."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_selftest_reports_green_and_exits_zero():
    r = subprocess.run([sys.executable, "-I", str(ROOT / "gate.py"), "--selftest"],
                       capture_output=True, text=True, cwd=ROOT, timeout=120)
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert r.stdout.strip().splitlines()[-1] == "SELFTEST: GREEN 3/3"


def _gate(*args):
    return subprocess.run([sys.executable, "-I", str(ROOT / "gate.py"), *args],
                          capture_output=True, text=True, cwd=ROOT, timeout=120)


def test_report_only_exits_zero_on_bad_fixture_and_prints_would_block():
    bad = str(ROOT / "fixtures/bad/bucket-public.yaml")
    r = _gate("--report-only", str(ROOT / "policy"), bad)
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert "BUCKET_PUBLIC" in r.stdout
    assert "GATE: REPORT-ONLY, would block" in r.stdout


def test_report_only_is_silent_on_good_fixture():
    good = str(ROOT / "fixtures/good/bucket-ok.yaml")
    r = _gate("--report-only", str(ROOT / "policy"), good)
    assert r.returncode == 0
    assert "would block" not in r.stdout


def test_without_flag_bad_fixture_still_blocks():
    r = _gate(str(ROOT / "policy"), str(ROOT / "fixtures/bad/bucket-public.yaml"))
    assert r.returncode == 1
    assert "would block" not in r.stdout
