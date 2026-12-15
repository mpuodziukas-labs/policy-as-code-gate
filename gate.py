"""conftest test, plus one rule: zero evaluated policy tests is a failure.

usage: gate.py POLICY_DIR FILE [--json]
An empty top-level array holds no documents, so conftest runs nothing and exits 0.
This wrapper exits 1 with `GATE FAIL: zero policy tests evaluated` in that case,
and in any case where conftest exits 0 but its JSON cannot be read.
Otherwise it passes conftest's output and exit code through.
"""
import json
import os
import shutil
import subprocess
import sys

CONFTEST = shutil.which("conftest") or "/opt/homebrew/bin/conftest"


def evaluated(entries):
    return sum(e.get("successes", 0) + len(e.get("failures") or []) + len(e.get("warnings") or [])
               + len(e.get("exceptions") or []) for e in entries)


def main(argv):
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if len(args) != 2:
        print("usage: gate.py POLICY_DIR FILE [--json]", file=sys.stderr)
        return 2
    policy, path = args
    base = [CONFTEST, "test", "--no-color", "-p", policy, path]
    j = subprocess.run(base + ["--output", "json"], capture_output=True, text=True)
    if as_json:
        sys.stdout.write(j.stdout)
        sys.stderr.write(j.stderr)
    else:
        t = subprocess.run(base, capture_output=True, text=True)
        sys.stdout.write(t.stdout)
        sys.stderr.write(t.stderr)
    if j.returncode != 0:
        return j.returncode
    try:
        n = evaluated(json.loads(j.stdout))
    except (ValueError, AttributeError, TypeError):
        n = 0
    if n == 0:
        print(f"GATE FAIL: zero policy tests evaluated for {os.path.basename(path)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
