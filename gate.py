"""conftest test, plus one rule: zero evaluated policy tests is a failure.

usage: gate.py [--report-only] POLICY_DIR FILE [--json]
       gate.py --selftest
--report-only runs every check and prints the same findings, then exits 0. When the gate
would have failed it also prints `GATE: REPORT-ONLY, would block` on stdout.
--selftest runs the gate on one planted-pass and one planted-fail fixture, then the
planted-fail fixture again with --report-only, and prints
`SELFTEST: GREEN 3/3` (exit 0) or `SELFTEST: RED n/3` (exit 1).
An empty top-level array holds no documents, so conftest runs nothing and exits 0.
This wrapper exits 1 with `GATE FAIL: zero policy tests evaluated` in that case,
and in any case where conftest exits 0 but its JSON cannot be read.
A JSON or YAML file that repeats a key in one mapping is rejected before conftest runs
(`GATE FAIL: duplicate key`), because the parser would keep only the last value.
YAML needs PyYAML; without it the gate prints a warning and skips the YAML check.
Otherwise it passes conftest's output and exit code through.
"""
import json
import os
import shutil
import subprocess
import sys

try:
    import yaml
except ImportError:
    yaml = None

WOULD_BLOCK = "GATE: REPORT-ONLY, would block"
CONFTEST = shutil.which("conftest") or "/opt/homebrew/bin/conftest"


def evaluated(entries):
    return sum(e.get("successes", 0) + len(e.get("failures") or []) + len(e.get("warnings") or [])
               + len(e.get("exceptions") or []) for e in entries)


def _pairs(pairs):
    seen = set()
    for k, _ in pairs:
        if k in seen:
            raise ValueError(f"duplicate key {k!r}")
        seen.add(k)
    return dict(pairs)


def duplicate_key(path):
    """Return a message naming the first repeated key, or None."""
    try:
        text = open(path, encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        return None
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".json":
            json.loads(text, object_pairs_hook=_pairs)
        elif ext in (".yaml", ".yml"):
            if yaml is None:
                print("GATE WARN: PyYAML missing, duplicate-key check skipped for YAML", file=sys.stderr)
                return None

            class Strict(yaml.SafeLoader):
                pass

            def mapping(loader, node):
                _pairs([(loader.construct_object(k, deep=True), None) for k, _ in node.value])
                return loader.construct_mapping(node)

            Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
            list(yaml.load_all(text, Loader=Strict))
    except ValueError as e:
        if str(e).startswith("duplicate key"):
            return str(e)
    except Exception:
        return None
    return None


def selftest():
    here = os.path.dirname(os.path.abspath(__file__))
    policy = os.path.join(here, "policy")
    cases = [("fixtures/good/bucket-ok.yaml", 0, []), ("fixtures/bad/bucket-public.yaml", 1, []),
             ("fixtures/bad/bucket-public.yaml", 0, ["--report-only"])]
    ok = 0
    for rel, want, flags in cases:
        r = subprocess.run([sys.executable, os.path.abspath(__file__), *flags, policy, os.path.join(here, rel)],
                           capture_output=True, text=True)
        hit = r.returncode == want
        if flags:
            hit = hit and WOULD_BLOCK in r.stdout
        ok += hit
        print(f"{'PASS' if hit else 'FAIL'} {rel} {' '.join(flags)} exit={r.returncode} want={want}")
    print(f"SELFTEST: {'GREEN' if ok == len(cases) else 'RED'} {ok}/{len(cases)}")
    return 0 if ok == len(cases) else 1


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    if "--report-only" in argv:
        rc = gate([a for a in argv if a != "--report-only"])
        if rc == 2:  # usage error, nothing was checked
            return 2
        if rc != 0:
            sys.stdout.write(WOULD_BLOCK + "\n")
            sys.stdout.flush()
        return 0
    return gate(argv)


def gate(argv):
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if len(args) != 2:
        print("usage: gate.py POLICY_DIR FILE [--json]", file=sys.stderr)
        return 2
    policy, path = args
    dup = duplicate_key(path)
    if dup:
        print(f"GATE FAIL: {dup} in {os.path.basename(path)}", file=sys.stderr)
        return 1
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
