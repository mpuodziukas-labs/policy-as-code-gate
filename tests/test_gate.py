"""pytest wrapper so `pytest` runs the same oracle as `python3 verify.py`.

Needs `conftest` on PATH (or at /opt/homebrew/bin/conftest).
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(script):
    return subprocess.run(
        [sys.executable, "-I", str(ROOT / script)],
        capture_output=True, text=True, cwd=ROOT,
    )


def test_verify_all_green():
    r = run("verify.py")
    last = r.stdout.strip().splitlines()[-1]
    m = re.fullmatch(r"VERIFY (\d+)/(\d+)", last)
    assert m, r.stdout
    assert m.group(1) == m.group(2) and int(m.group(2)) > 0, r.stdout
    assert r.returncode == 0


def test_every_mutant_is_killed():
    r = run("mutate.py")
    last = r.stdout.strip().splitlines()[-1]
    m = re.fullmatch(r"mutants killed (\d+)/(\d+)", last)
    assert m, r.stdout
    assert m.group(1) == m.group(2) and int(m.group(2)) >= 3, r.stdout
    assert r.returncode == 0


def test_verify_fails_when_unit_tests_are_empty(tmp_path):
    import os
    import shutil

    pdir = tmp_path / "policy"
    shutil.copytree(ROOT / "policy", pdir)
    (pdir / "policy_test.rego").write_text("package main\n")
    r = subprocess.run(
        [sys.executable, "-I", str(ROOT / "verify.py")],
        capture_output=True, text=True, cwd=ROOT,
        env=dict(os.environ, POLICY_DIR=str(pdir)),
    )
    assert r.returncode != 0, r.stdout
    assert "FAIL conftest verify" in r.stdout, r.stdout
