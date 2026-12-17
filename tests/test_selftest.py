"""gate.py --selftest runs the gate on one planted-pass and one planted-fail fixture."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_selftest_reports_green_and_exits_zero():
    r = subprocess.run([sys.executable, "-I", str(ROOT / "gate.py"), "--selftest"],
                       capture_output=True, text=True, cwd=ROOT, timeout=120)
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert r.stdout.strip().splitlines()[-1] == "SELFTEST: GREEN 2/2"
