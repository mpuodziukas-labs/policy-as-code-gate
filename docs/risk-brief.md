# Risk brief

Scope: a Rego gate over two synthetic config kinds, `storage_bucket` and `model_endpoint`. The schema is invented. All output below was printed by the commands shown, from the repo root. Tool version: `make regen` prints `Conftest: dev` and `OPA: 1.19.0` first (command: `conftest --version`), and every number quoted here was measured on that build. CI pins conftest 0.71.1. That version was not run here, so results on it are a limit, not a measurement.

## What it does not detect (limits first)

- A real provider schema or a real Terraform plan. The rules read an invented shape.
- Drift between a deployed resource and its declared config, and any rule across two resources.
- A duplicate key whose first value is the bad one. The parser keeps the last value before the policy runs. Planted check: `public_access: true` then `public_access: false` passes with `7 tests, 7 passed`.
- Anything outside the seven rules. A new resource kind is denied as `KIND_UNKNOWN` until a rule is written.
- Gaps in the mutant set. One author wrote the policies, the fixtures and the 19 mutants.

Two gaps are reproduced below, one false pass and one false fail.

## False pass: an empty top-level array

An input the gate accepts but should not. A file holding `[]` has zero documents, so no rule runs and conftest exits 0.

```
make false-pass
```

Input: `examples/false-pass-empty-array.json`. Output:

```
0 tests, 0 passed, 0 warnings, 0 failures, 0 exceptions
exit=0
```

The repo records it as OPEN: `tests/test_hostile.py::test_empty_array_is_not_a_pass` is a strict xfail. Mitigation in the README: reject empty arrays in a pre-step.

## False fail: a numeric owner

An input the gate rejects but, on its own message, should not. `tags.owner: 4021` in YAML parses as a number. The rule needs a string, so it fires.

```
make false-fail
```

Input: `examples/false-fail-numeric-owner.yaml`. Output:

```
FAIL - examples/false-fail-numeric-owner.yaml - main - TAG_OWNER_MISSING: b-numeric-owner needs a non-empty tags.owner

7 tests, 6 passed, 0 warnings, 1 failure, 0 exceptions
exit=1
```

The owner is present and non-empty, yet the message says it is missing. `SPEC.md` R5 says the owner must be a string, so the rule follows the spec. The spec and the message disagree on a team that uses numeric ids. Fix by quoting the value (`owner: "4021"`) or by changing R5.

## What can go wrong, and how it is detected

| risk | detected by | command |
|---|---|---|
| public bucket or endpoint, unencrypted bucket, unlisted model | named deny codes per fixture | `make regen` |
| empty, mistyped or scalar input read as a pass | `KIND_UNKNOWN` plus hostile cases | `make hostile` |
| unparseable file read as a pass | expected outcome `ERROR` | `make bad-parse` |
| a rule deleted or weakened | 19 single-change mutants | `make mutants` |
| zero unit tests read as a pass | nonzero-count check in `verify.py` | `make unit` |

## Residual risk

- Open: the empty array (false pass above) and the duplicate key.
- Open: the numeric owner (false fail above) blocks a valid config until the value is quoted.
- Unmeasured: behaviour on conftest 0.71.1 from this machine, and fit with any real organization's model list and tag vocabulary.
- Human step: someone must choose the allowed models and tag values. The gate checks the list, not whether the list is right.

## One policy case worked through

Rule `MODEL_NOT_ALLOWED` (`policy/model_endpoint.rego`): the endpoint `model` must be in `{"acme-small-1", "acme-medium-2"}`.

Input `fixtures/bad/model-not-allowed.json`:

```
{"kind":"model_endpoint","name":"shadow-model","model":"unvetted-model-7","public":false,"tags":{"owner":"ml-platform","data_classification":"internal"}}
```

Command and output:

```
conftest test --no-color -p policy fixtures/bad/model-not-allowed.json
FAIL - fixtures/bad/model-not-allowed.json - main - MODEL_NOT_ALLOWED: endpoint shadow-model uses a model outside the allowed list

7 tests, 6 passed, 0 warnings, 1 failure, 0 exceptions
```

Exit code 1. The other six rules pass, so one named code fires. `python3 verify.py` expects exactly this code for this file in `fixtures/expected.tsv`. Mutant "add an unvetted model to the allowed list" turns that line red, which is how the suite shows the rule can fail.
