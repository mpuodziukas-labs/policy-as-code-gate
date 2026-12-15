# Decision memo: may this config ship?

## Limits

- The schema is invented. Nothing here shows the rules work on a real provider format or a real Terraform plan.
- An empty top-level array is accepted with zero tests run (`make false-pass`).
- A numeric owner such as `owner: 4021` in YAML is denied (`make false-fail`).
- A duplicate key is resolved by the parser before the policy runs, so the dropped value is never checked.
- One author wrote the policies, the fixtures and the 19 mutants. The mutants show the suite notices those 19 changes, not others.
- Tool version: the figures in this repo were measured on `Conftest: dev`, `OPA: 1.19.0`, printed by `make regen` (first lines of output, from `conftest --version`). CI pins conftest 0.71.1. That version was not run here, so the same figures on it are not measured.

## Decision

Whether a storage-bucket or model-endpoint config may merge. The gate answers per file: no deny message means it may merge, any deny message means it may not. All configs in this repo are synthetic and the schema is invented.

## Owner role

The policy owner: the role that edits `policy/*.rego` and `fixtures/expected.tsv`. The repo names no person and no team for this role. The resource owner is a different thing: each config carries `tags.owner`, and the gate checks that it holds a letter or digit.

## Threshold

- Any deny message on a config is a breach for that config. There is no score and no tolerance.
- The gate itself must show `VERIFY 39/39` and `mutants killed 19/19`. Anything short of N/N is a breach of the gate.
- Seven rules: `KIND_UNKNOWN`, `BUCKET_PUBLIC`, `BUCKET_UNENCRYPTED`, `ENDPOINT_PUBLIC`, `MODEL_NOT_ALLOWED`, `TAG_OWNER_MISSING`, `TAG_CLASSIFICATION_INVALID`. A missing or mistyped field counts as a violation.

## Action on breach

- `conftest test` exits 1 and prints the deny code. The config does not merge until the config is fixed.
- If `python3 verify.py` or `python3 mutate.py` exits 1, the policy or the fixtures changed in a way the suite does not accept. Fix the change. Do not edit `fixtures/expected.tsv` to make it green without a reason in the commit.
- CI runs the same two commands on every push (`.github/workflows/ci.yml`).

## Evidence command

```
make regen      # last line: VERIFY 39/39
make mutants    # last line: mutants killed 19/19
make test       # verify plus the pytest wrapper
```

Per-control commands are in [control-table.md](control-table.md).
