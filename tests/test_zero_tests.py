"""gate.py fails closed when zero policy tests evaluated; otherwise it passes conftest's verdict through."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def gate(path):
    return subprocess.run([sys.executable, "-I", str(ROOT / "gate.py"), str(ROOT / "policy"), str(path)],
                          capture_output=True, text=True, cwd=ROOT, timeout=120)


@pytest.mark.parametrize("name,body", [("empty_array.json", b"[]"), ("empty_array.yaml", b"[]\n")])
def test_empty_array_fails_with_a_clear_line(tmp_path, name, body):
    p = tmp_path / name
    p.write_bytes(body)
    r = gate(p)
    assert r.returncode == 1, (r.stdout, r.stderr)
    assert "GATE FAIL: zero policy tests evaluated" in r.stderr


def test_good_fixture_still_passes():
    r = gate(ROOT / "fixtures/good/bucket-ok.yaml")
    assert r.returncode == 0, (r.stdout, r.stderr)


def test_bad_fixture_still_denied():
    r = gate(ROOT / "fixtures/bad/bucket-public.yaml")
    assert r.returncode == 1 and "BUCKET_PUBLIC" in r.stdout


def test_duplicate_key_is_the_documented_false_pass():
    r = gate(ROOT / "examples/false-pass-duplicate-key.json")
    assert r.returncode == 0, (r.stdout, r.stderr)
