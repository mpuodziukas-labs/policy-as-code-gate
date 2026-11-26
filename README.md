Proves: Rego policies over synthetic infrastructure and AI-deployment configs deny each planted-bad config by name and pass the good ones, checked by conftest with unit tests and a mutation check.

All configs in this repo are synthetic. Names, owners and models are invented.

## Quickstart

Requires `conftest` (it bundles the OPA engine) and Python 3.

```
python3 verify.py
```

It runs `conftest verify` on the Rego unit tests, then `conftest test` on every fixture listed in `fixtures/expected.tsv`. It prints `VERIFY N/N` as the last line and exits 1 on any miss. Current result: `VERIFY 18/18`.

Mutation check:

```
python3 mutate.py
```

It copies `policy/` into `.tmp/` (gitignored), confirms the unmodified copy passes, deletes the `BUCKET_PUBLIC` deny rule from a second copy, and confirms verify then fails. Current result: control `VERIFY 18/18`, mutant `VERIFY 16/18`.

## What is checked

| Code | Rule | Related control |
|---|---|---|
| BUCKET_PUBLIC | storage bucket must set `public_access: false` | AC-3 |
| BUCKET_UNENCRYPTED | storage bucket must set `encryption.enabled: true` | SC-28 |
| ENDPOINT_PUBLIC | model endpoint must set `public: false` | AC-3 |
| MODEL_NOT_ALLOWED | endpoint `model` must be in the allowed list in `policy/model_endpoint.rego` | CM-6 |
| TAG_OWNER_MISSING | `tags.owner` must be a non-empty string | |
| TAG_CLASSIFICATION_INVALID | `tags.data_classification` must be public, internal, confidential or restricted | |

A missing field counts as a violation, so the policies deny when unsure.

## Planted failures

Each file in `fixtures/bad/` breaks one rule and is checked for that rule's code, not only for a nonzero exit:

- `bucket-public.yaml`: BUCKET_PUBLIC
- `bucket-unencrypted.yaml`: BUCKET_UNENCRYPTED
- `endpoint-public.json`: ENDPOINT_PUBLIC
- `model-not-allowed.json`: MODEL_NOT_ALLOWED
- `missing-owner.yaml`: TAG_OWNER_MISSING
- `missing-classification.json`: TAG_CLASSIFICATION_INVALID

`fixtures/good/` holds one passing bucket and one passing endpoint. `verify.py` also fails if the fixture list is empty or a fixture file is not listed.

## Layout

- `policy/*.rego`: the policies
- `policy/policy_test.rego`: unit tests, named by requirement number from `SPEC.md`
- `fixtures/`: good and bad configs plus `expected.tsv`
- `verify.py`, `mutate.py`: the two commands above

## Limits

- The config schema (`kind`, `public_access`, `encryption`, `tags`) is invented for this repo. It is not a real cloud provider format.
- Six rules over two resource kinds. No Terraform plan parsing, no network or IAM rules.
- The mutation check deletes one rule. It shows the suite notices that loss, not that every rule is covered.
- The control ids are pointers for orientation. This repo does not claim compliance with any framework.
