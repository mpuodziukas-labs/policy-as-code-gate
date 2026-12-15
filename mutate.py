"""Mutation self-check.

1. Copy policy/ to .tmp/mutation/control and confirm verify.py passes (control).
2. For each mutant: copy policy/ again, apply one change, and confirm verify.py
   goes RED. A mutant that still passes means the suite cannot see that change.

Prints `mutants killed K/K`. Exit 0 only if the control is GREEN and every mutant is RED.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / ".tmp" / "mutation"

# (name, file, old text, new text). new == None deletes the whole blank-line-separated block
# that contains `old`. `old` must occur exactly once in the file.
MUTANTS = [
    ("delete BUCKET_PUBLIC rule", "storage.rego", "BUCKET_PUBLIC", None),
    ("delete KIND_UNKNOWN rule", "kind.rego", "KIND_UNKNOWN", None),
    ("delete TAG_OWNER_MISSING rule", "tags.rego", "TAG_OWNER_MISSING", None),
    ("flip ENDPOINT_PUBLIC deny to allow", "model_endpoint.rego",
     "not input.public == false", "input.public == false"),
    ("weaken equality: public_access == false to == true", "storage.rego",
     "not input.public_access == false", "not input.public_access == true"),
    ("drop model_endpoint from tagged kinds", "tags.rego",
     'tagged_kinds := {"storage_bucket", "model_endpoint"}', 'tagged_kinds := {"storage_bucket"}'),
    ("add an unvetted model to the allowed list", "model_endpoint.rego",
     '"acme-medium-2"}', '"acme-medium-2", "other-model-9"}'),
    ("accept any classification string", "tags.rego",
     "input.tags.data_classification in classifications", "is_string(input.tags.data_classification)"),
    ("weaken owner check to non-empty only", "tags.rego",
     "regex.match(`[\\p{L}\\p{N}]`, input.tags.owner)", 'input.tags.owner != ""'),
    ("let a missing name silence the rules", "kind.rego",
     'object.get(input, "name", "<unnamed>")', "input.name"),
    ("model prefix match instead of allowlist", "model_endpoint.rego",
     "input.model in allowed_models", 'startswith(input.model, "acme-")'),
    ("widen classifications with secret", "tags.rego",
     '"restricted"}', '"restricted", "secret"}'),
    ("drop restricted classification", "tags.rego",
     '"confidential", "restricted"}', '"confidential"}'),
    ("drop public classification", "tags.rego",
     '{"public", "internal"', '{"internal"'),
    ("drop acme-medium-2 from allowed models", "model_endpoint.rego",
     '"acme-small-1", "acme-medium-2"', '"acme-small-1"'),
    ("widen tagged kinds with k8s_pod", "tags.rego",
     '"model_endpoint"}', '"model_endpoint", "k8s_pod"}'),
    ("owner regex accepts punctuation", "tags.rego",
     "[\\p{L}\\p{N}]", "[\\p{L}\\p{N}\\p{P}]"),
    ("owner regex accepts symbols", "tags.rego",
     "[\\p{L}\\p{N}]", "[\\p{L}\\p{N}\\p{S}]"),
    ("owner regex accepts combining marks", "tags.rego",
     "[\\p{L}\\p{N}]", "[\\p{L}\\p{N}\\p{M}]"),
    ("zero evaluated tests passes", "gate.py", "if n == 0:", "if False:"),
]


def verify(policy_dir, gate_py=None):
    env = dict(os.environ, POLICY_DIR=str(policy_dir))
    if gate_py:
        env["GATE_PY"] = str(gate_py)
    r = subprocess.run(
        [sys.executable, "-I", str(ROOT / "verify.py")],
        capture_output=True, text=True, env=env,
    )
    last = (r.stdout.strip().splitlines() or [""])[-1]
    return r.returncode, last


def apply(target, old, new):
    """Return mutated text, or None if the mutation could not be isolated."""
    text = target.read_text()
    if text.count(old) != 1 and new is not None:
        return None
    if new is not None:
        return text.replace(old, new)
    blocks = text.split("\n\n")
    kept = [b for b in blocks if old not in b]
    if len(kept) != len(blocks) - 1:
        return None
    return "\n\n".join(kept)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    control = WORK / "control"
    # fresh copies overwrite any earlier run's files (.tmp/ is gitignored)
    shutil.copytree(ROOT / "policy", control, dirs_exist_ok=True)
    crc, cline = verify(control)
    print(f"control: rc={crc} {cline}")
    if crc != 0:
        print("MUTATION FAIL: control is not GREEN")
        return 1

    killed = 0
    for i, (name, fname, old, new) in enumerate(MUTANTS):
        mdir = WORK / f"mutant-{i:02d}"
        shutil.copytree(ROOT / "policy", mdir, dirs_exist_ok=True)
        if fname == "gate.py":
            # a code mutant: copy the wrapper next to the policy copy and point verify at it
            shutil.copy(ROOT / "gate.py", mdir / "gate.py")
        mutated = apply(mdir / fname, old, new)
        if mutated is None:
            print(f"MUTATION FAIL: could not isolate mutant '{name}'")
            return 1
        (mdir / fname).write_text(mutated)
        mrc, mline = verify(mdir, mdir / "gate.py" if fname == "gate.py" else None)
        dead = mrc != 0
        killed += dead
        print(f"{'killed  ' if dead else 'SURVIVED'} {name}: rc={mrc} {mline}")

    print(f"mutants killed {killed}/{len(MUTANTS)}")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
