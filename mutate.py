"""Mutation self-check.

1. Copy policy/ to .tmp/mutation/control and confirm verify.py passes (control).
2. Copy again to .tmp/mutation/mutant, delete the BUCKET_PUBLIC deny rule, and
   confirm verify.py goes RED.
Exit 0 only if the control is GREEN and the mutant is RED.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / ".tmp" / "mutation"
RULE_MARK = "BUCKET_PUBLIC"


def verify(policy_dir):
    env = dict(os.environ, POLICY_DIR=str(policy_dir))
    r = subprocess.run(
        [sys.executable, "-I", str(ROOT / "verify.py")],
        capture_output=True, text=True, env=env,
    )
    last = (r.stdout.strip().splitlines() or [""])[-1]
    return r.returncode, last


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    control, mutant = WORK / "control", WORK / "mutant"
    # fresh copies overwrite any earlier run's files (.tmp/ is gitignored)
    shutil.copytree(ROOT / "policy", control, dirs_exist_ok=True)
    shutil.copytree(ROOT / "policy", mutant, dirs_exist_ok=True)

    target = mutant / "storage.rego"
    blocks = target.read_text().split("\n\n")
    kept = [b for b in blocks if RULE_MARK not in b]
    if len(kept) != len(blocks) - 1:
        print("MUTATION FAIL: could not isolate exactly one rule to delete")
        return 1
    target.write_text("\n\n".join(kept))

    crc, cline = verify(control)
    print(f"control: rc={crc} {cline}")
    mrc, mline = verify(mutant)
    print(f"mutant (deleted {RULE_MARK} rule): rc={mrc} {mline}")

    if crc == 0 and mrc != 0:
        print("MUTATION OK: control GREEN, mutant RED")
        return 0
    print("MUTATION FAIL: expected control GREEN and mutant RED")
    return 1


if __name__ == "__main__":
    sys.exit(main())
