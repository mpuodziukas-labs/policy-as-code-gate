# Decision memo: may this config ship?

## Limits

- The schema is invented. Nothing here shows the rules work on a real provider format or a real Terraform plan.
- A duplicate key is resolved by the parser before the policy runs. `gate.py` rejects it (`make false-pass` exits 1); plain `conftest test` does not, and the YAML check needs PyYAML.
- A numeric owner such as `owner: 4021` in YAML is denied (`make false-fail`).
- One author wrote the policies, the fixtures and the 20 mutants. The mutants show the suite notices those 20 changes, not others.
- Tool version: the figures in this repo were measured on `Conftest: dev`, `OPA: 1.19.0`, printed by `make regen` (first lines of output, from `conftest --version`). CI pins conftest 0.71.1. That version was not run here, so the same figures on it are not measured.

## Decision

Whether a storage-bucket or model-endpoint config may merge. The gate answers per file: no deny message means it may merge, any deny message means it may not. All configs in this repo are synthetic and the schema is invented.

### Any deny message holds the config, with no score

There is no tolerance. A missing or mistyped field counts as a violation, so a config that cannot be read as a clean one does not merge.
`make regen` ends with `VERIFY 43/43`; `make false-fail` prints `1 failure` for a numeric owner.

### The gate must prove it still catches things

The merge answer is only as good as the policies, so the gate fails when its own checks fall short of N/N. Zero evaluated tests is also a breach, which plain `conftest test` does not catch.
`make mutants` ends with `mutants killed 20/20`; `make zero-tests` prints `0 tests` and `exit=1`.

### A clean answer misses what the parser drops

The parser keeps the last duplicate key, so no rule checks the dropped value; `gate.py` rejects the repeat first, plain conftest does not. One author wrote the policies, the fixtures and the 20 mutants. No deny message means the checked rules hold, not that the config is safe.
`make false-pass` prints `GATE FAIL: duplicate key` and `exit=1` on a config with a duplicate key.

## Owner role

The policy owner: the role that edits `policy/*.rego` and `fixtures/expected.tsv`. The repo names no person and no team for this role. The resource owner is a different thing: each config carries `tags.owner`, and the gate checks that it holds a letter or digit.

## Threshold

- Any deny message on a config is a breach for that config. There is no score and no tolerance.
- The gate itself must show `VERIFY 43/43` and `mutants killed 20/20`. Anything short of N/N is a breach of the gate.
- Zero evaluated policy tests is a breach: `python3 gate.py policy <file>` exits 1 with `GATE FAIL: zero policy tests evaluated` (`make zero-tests`). Plain `conftest test` alone does not do this.
- Seven rules: `KIND_UNKNOWN`, `BUCKET_PUBLIC`, `BUCKET_UNENCRYPTED`, `ENDPOINT_PUBLIC`, `MODEL_NOT_ALLOWED`, `TAG_OWNER_MISSING`, `TAG_CLASSIFICATION_INVALID`. A missing or mistyped field counts as a violation.

## Action on breach

- `conftest test` exits 1 and prints the deny code. The config does not merge until the config is fixed.
- If `python3 verify.py` or `python3 mutate.py` exits 1, the policy or the fixtures changed in a way the suite does not accept. Fix the change. Do not edit `fixtures/expected.tsv` to make it green without a reason in the commit.
- CI runs the same two commands on every push (`.github/workflows/ci.yml`).

## Evidence command

```
make regen      # last line: VERIFY 43/43
make mutants    # last line: mutants killed 20/20
make test       # verify plus the pytest wrapper
```

Per-control commands are in [control-table.md](control-table.md).
