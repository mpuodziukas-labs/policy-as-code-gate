# policy-as-code-gate

Proves: Rego policies over synthetic infrastructure and AI-deployment configs deny each planted-bad config by name, deny empty-file, empty-object, mistyped and unparseable inputs instead of passing them, and pass the good ones, checked by conftest with unit tests and a nineteen-mutant mutation check.

All configs in this repo are synthetic. Names, owners and models are invented.

## Quickstart

Requires `conftest` (it bundles the OPA engine) and Python 3.

Install conftest 0.71.1, the version CI pins. Download the release archive for your platform from
`https://github.com/open-policy-agent/conftest/releases/tag/v0.71.1`, check it against the
`checksums.txt` published on that release (CI does this for the Linux x86_64 archive, see
`.github/workflows/ci.yml`), and put the `conftest` binary on your `PATH`. Then check
`conftest --version`. For the pytest wrapper only, run
`python3 -m pip install --require-hashes -r requirements-dev.txt`.

The figures below were measured on a local build that prints `Conftest: dev` and `OPA: 1.19.0`, not
on 0.71.1. Expect the same lines on 0.71.1; that is the CI result, not a local measurement.

```
python3 verify.py
```

It runs `conftest verify` on the Rego unit tests, then `conftest test` on every fixture listed in `fixtures/expected.tsv`, then one generated ~7 MB input. It prints `VERIFY N/N` as the last line and exits 1 on any miss. Result on the local build, 2026-12-13: `VERIFY 39/39`.

Mutation check:

```
python3 mutate.py
```

It copies `policy/` into `.tmp/` (gitignored), confirms the unmodified copy passes, then applies nineteen single-change mutants one at a time (delete a rule, flip a deny to an allow, weaken an equality, widen the model list, drop a tagged kind, widen the owner regex, and others) and confirms verify fails on each. Result on the local build, 2026-12-13: control `VERIFY 39/39`, last line `mutants killed 19/19`.

`python3 -m pytest tests/` runs both commands as tests.

## What is checked

| Code | Rule | Related control |
|---|---|---|
| KIND_UNKNOWN | input `kind` must be `storage_bucket` or `model_endpoint`; an empty file, `{}`, a scalar or a mistyped kind is denied; an empty top-level array is not covered, see Limitations | |
| BUCKET_PUBLIC | storage bucket must set `public_access: false` | AC-3 |
| BUCKET_UNENCRYPTED | storage bucket must set `encryption.enabled: true` | SC-28 |
| ENDPOINT_PUBLIC | model endpoint must set `public: false` | AC-3 |
| MODEL_NOT_ALLOWED | endpoint `model` must be in the allowed list in `policy/model_endpoint.rego` | CM-6 |
| TAG_OWNER_MISSING | `tags.owner` must be a string with at least one letter or digit | |
| TAG_CLASSIFICATION_INVALID | `tags.data_classification` must be public, internal, confidential or restricted | |

A missing field counts as a violation, so the policies deny when unsure. A missing `name` does not silence a rule.

## Planted failures

Each file in `fixtures/bad/` breaks one rule and is checked for that rule's code, not only for a nonzero exit:

- `bucket-public.yaml`: BUCKET_PUBLIC
- `bucket-unencrypted.yaml`: BUCKET_UNENCRYPTED
- `endpoint-public.json`: ENDPOINT_PUBLIC
- `model-not-allowed.json`: MODEL_NOT_ALLOWED
- `missing-owner.yaml`, `whitespace-owner.json`, `zero-width-owner.json`: TAG_OWNER_MISSING
- `missing-classification.json`: TAG_CLASSIFICATION_INVALID
- `empty-file.yaml`, `empty-object.json`, `typo-kind.json`, `unicode-kind.json`: KIND_UNKNOWN
- `bucket-no-name.json`, `endpoint-no-name.json`: the field rule still fires with no `name`
- `malformed.json`, `malformed.yaml`: conftest must exit nonzero with an error and no verdict

`fixtures/good/` holds one passing bucket and one passing endpoint. `verify.py` also fails if the fixture list is empty, a row is malformed, or a fixture file is not listed.

## Layout

- `policy/*.rego`: the policies
- `policy/policy_test.rego`: unit tests, named by requirement number from `SPEC.md`
- `fixtures/`: good and bad configs plus `expected.tsv`
- `verify.py`, `mutate.py`: the two commands above
- `tests/test_gate.py`: pytest wrapper around both

## Honesty Statement

- Every config, name, owner and model here is synthetic. This is not a production deployment and was never run against a real cloud account, a real Terraform plan or real data.
- Measured: the 18 fixtures get the verdict listed in `fixtures/expected.tsv`; the Rego unit tests pass; a ~7 MB input is still denied; nineteen specific single-change mutants are each caught by the suite.
- The figures above were measured with the local build whose `conftest --version` prints `Conftest: dev` and `OPA: 1.19.0`. CI pins conftest 0.71.1. The result on that pinned build is not measured locally.
- Not measured: fit with any real provider schema, coverage of resource kinds or fields beyond the seven rules, behavior under conftest versions other than the one CI pins, and whether the allowed-model list or tag vocabulary matches any real organization.
- The control ids in the table are pointers for orientation only. This repo does not claim compliance with any framework.

## Limitations

- The config schema (`kind`, `public_access`, `encryption`, `tags`) is invented for this repo. It is not a real cloud provider format.
- Seven rules over two resource kinds. No Terraform plan parsing, no network or IAM rules.
- A file whose top level is an empty array holds no documents; conftest exits 0 with no verdict. Reject empty arrays in a pre-step.
- The mutation check applies nineteen hand-picked changes. It shows the suite notices those changes, not that every possible change is covered.
- A JSON or YAML file that repeats a key (`public_access: true` then `public_access: false`) is resolved by the parser, last value wins, before any policy runs. The policies cannot see the dropped value.
- The owner check requires a letter or digit. It does not check that the owner is a real team.
