"""Run conftest verify, then conftest test on every fixture in fixtures/expected.tsv.

Prints one line per check and a final `VERIFY N/N`. Exit 1 on any miss.
POLICY_DIR (env) overrides the policy directory; mutate.py uses this.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFTEST = shutil.which("conftest") or "/opt/homebrew/bin/conftest"
POLICY_DIR = os.environ.get("POLICY_DIR", str(ROOT / "policy"))
FIXTURES = ROOT / "fixtures"
GATE = os.environ.get("GATE_PY", str(ROOT / "gate.py"))

total = 0
ok = 0


def check(name, passed):
    global total, ok
    total += 1
    ok += bool(passed)
    print(("ok   " if passed else "FAIL ") + name)


def run(args):
    return subprocess.run([CONFTEST, *args], capture_output=True, text=True, cwd=ROOT)


def gate(path):
    return subprocess.run([sys.executable, "-I", GATE, POLICY_DIR, str(path), "--json"],
                          capture_output=True, text=True, cwd=ROOT)


def main():
    v = run(["verify", "-p", POLICY_DIR])
    last = (v.stdout + v.stderr).strip().splitlines()[-1:] or [""]
    print(last[0])
    # zero unit tests must not pass: need a nonzero count and every test passed
    plain = re.sub(r"\x1b\[[0-9;]*m", "", last[0])
    check(
        "conftest verify",
        v.returncode == 0 and re.search(r"\b([1-9]\d*) tests, \1 passed", plain) is not None,
    )

    rows = []
    tsv = FIXTURES / "expected.tsv"
    if tsv.exists():
        for line in tsv.read_text().splitlines():
            if line.strip():
                parts = line.split("\t")
                if len(parts) != 2:
                    check(f"expected.tsv row is two tab-separated fields: {line!r}", False)
                    continue
                rows.append((parts[0], parts[1]))
    check(f"fixture list has {len(rows)} rows", len(rows) > 0)

    listed = {rel for rel, _ in rows}
    on_disk = {
        str(p.relative_to(FIXTURES))
        for d in ("good", "bad")
        for p in (FIXTURES / d).rglob("*")
        if p.is_file()
    }
    for rel in sorted(on_disk):
        check(f"fixture {rel} is listed", rel in listed)
    for rel in sorted(listed - on_disk):
        check(f"listed fixture {rel} exists", False)

    for rel, expect in rows:
        if rel not in on_disk:
            continue
        r = gate(FIXTURES / rel)
        if expect == "ERROR":
            # unparseable input must fail loudly: nonzero exit, a message, no verdict
            check(
                f"{rel} errors loudly",
                r.returncode != 0 and "Error" in r.stderr and not r.stdout.strip(),
            )
            continue
        if expect == "ZERO_TESTS":
            # an input with no documents must fail the gate with the zero-tests line
            check(
                f"{rel} fails with zero tests evaluated",
                r.returncode == 1 and "GATE FAIL: zero policy tests evaluated" in r.stderr,
            )
            continue
        try:
            data = json.loads(r.stdout)
        except ValueError:
            check(f"{rel} (unparseable conftest output)", False)
            continue
        msgs = [f["msg"] for d in data for f in (d.get("failures") or [])]
        if expect == "PASS":
            check(f"{rel} passes", r.returncode == 0 and not msgs)
        else:
            check(
                f"{rel} denied with {expect}",
                r.returncode != 0 and any(m.startswith(expect + ":") for m in msgs),
            )

    # size hostility: a ~7 MB config that is public must still be denied
    pad = {f"k{i}": "v" * 10 for i in range(300000)}
    huge = {
        "kind": "storage_bucket", "name": "huge", "public_access": True,
        "encryption": {"enabled": True},
        "tags": {"owner": "x", "data_classification": "internal"}, "pad": pad,
    }
    scratch = ROOT / ".tmp"
    scratch.mkdir(exist_ok=True)
    big = scratch / "huge.json"
    big.write_text(json.dumps(huge))
    r = gate(big)
    try:
        msgs = [f["msg"] for d in json.loads(r.stdout) for f in (d.get("failures") or [])]
    except ValueError:
        msgs = []
    check(
        "huge (~7 MB) public bucket still denied with BUCKET_PUBLIC",
        r.returncode != 0 and any(m.startswith("BUCKET_PUBLIC:") for m in msgs),
    )

    print(f"VERIFY {ok}/{total}")
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
