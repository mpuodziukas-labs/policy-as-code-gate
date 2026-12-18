# policy-as-code-gate

[![CI](https://github.com/mpuodziukas-labs/policy-as-code-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/mpuodziukas-labs/policy-as-code-gate/actions/workflows/ci.yml)

Check the gate against a planted-pass fixture, a planted-fail fixture and the planted-fail fixture in report-only mode (needs `conftest` on PATH):

```
python3 gate.py --selftest
```

Usage: `python3 gate.py [--report-only] policy FILE`. `--report-only` runs every check, prints the same findings plus `GATE: REPORT-ONLY, would block` when the gate would fail, and exits 0. Start a new gate in report-only, then switch to blocking after the owning team agrees the threshold.

Built with AI coding agents that I directed. I set the design and reviewed every change.

Shows: Rego policies over synthetic infrastructure and AI-deployment configs. They deny each planted-bad config by name. They deny empty-file, empty-object, mistyped and unparseable inputs instead of passing them. They pass the good ones. Conftest checks them with unit tests and a twenty-mutant mutation check.

<!-- if-then:begin sha=2274fd41 -->
Deny a model-endpoint config that uses a model outside the allowed list

| if | then | expect |
|---|---|---|
| you have conftest 0.71.1 on PATH and want to see the policy deny one planted bad config | run `conftest test --no-color -p policy fixtures/bad/model-not-allowed.json` | exit 1, last lines below |

```text
FAIL - fixtures/bad/model-not-allowed.json - main - MODEL_NOT_ALLOWED: endpoint shadow-model uses a model outside the allowed list
7 tests, 6 passed, 0 warnings, 1 failure, 0 exceptions
```

| caught | limit |
|---|---|
| MODEL_NOT_ALLOWED: endpoint shadow-model uses a model outside the allowed list, 1 failure in 7 tests | plain conftest test, run without gate.py, still passes a duplicate key whose first value is the bad one |

Exit 1 here is the gate holding this repo's own planted cases. It does not grade any other result.
<!-- if-then:end -->

Read this as:

- Engineer: [control table](docs/control-table.md), every command is a make target.
- Framework reader: [control map](docs/control-map.md), which framework areas each check supports evidence for. Not a compliance claim.
- Analyst: [risk brief](docs/risk-brief.md), what is and is not detected, with output.
- Auditor: [decision memo](docs/decision-memo.md), one page: decision, owner role, threshold, action, evidence.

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

It runs `conftest verify` on the Rego unit tests, then `conftest test` on every fixture listed in `fixtures/expected.tsv`, then one generated ~7 MB input. Each fixture runs through `gate.py`, which fails any input where zero policy tests evaluated. It prints `VERIFY N/N` as the last line and exits 1 on any miss. Result on the local build, 2026-12-16: `VERIFY 43/43`.

Mutation check:

```
python3 mutate.py
```

It copies `policy/` into `.tmp/` (gitignored) and confirms the unmodified copy passes. Then it applies twenty single-change mutants one at a time. The mutants delete a rule, flip a deny to an allow, weaken an equality, or widen the model list. Others drop a tagged kind, widen the owner regex, and more. It confirms verify fails on each. Result on the local build, 2026-12-16: control `VERIFY 43/43`, last line `mutants killed 20/20`.

Selftest: `make selftest` is the planted-bug run. It plants each of the twenty bugs in a copy of the policies or of `gate.py`, one at a time. It passes only if verify turns red on every one.

`python3 -m pytest tests/` runs both commands as tests.

## What is checked

| Code | Rule | Related control |
|---|---|---|
| KIND_UNKNOWN | input `kind` must be `storage_bucket` or `model_endpoint`; an empty file, `{}`, a scalar or a mistyped kind is denied; an empty top-level array runs zero tests and fails in `gate.py` | |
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
- `empty-array.json`, `empty-array.yaml`: the gate fails with zero policy tests evaluated
- `malformed.json`, `malformed.yaml`: conftest must exit nonzero with an error and no verdict

`fixtures/good/` holds one passing bucket and one passing endpoint. `verify.py` also fails if the fixture list is empty, a row is malformed, or a fixture file is not listed.

## Layout

- `policy/*.rego`: the policies
- `policy/policy_test.rego`: unit tests, named by requirement number from `SPEC.md`
- `fixtures/`: good and bad configs plus `expected.tsv`
- `verify.py`, `mutate.py`: the two commands above
- `gate.py`: `conftest test` plus the zero-tests rule
- `examples/`: the planted false pass, false fail and zero-tests inputs behind the make targets
- `tests/test_gate.py`: pytest wrapper around both

## Trade-offs

- Chose deny-unless-explicitly-safe (`not input.public_access == false`) over matching known-bad values. A missing or mistyped field must not read as a pass. Cost: configs in an unfamiliar shape are denied until a rule is written ([0001](docs/decisions/0001-deny-unless-explicitly-safe.md)).
- Chose a catch-all `KIND_UNKNOWN` over trusting per-kind rules, because empty and mistyped input match no rule at all. Cost: a kind list to maintain by hand. An empty top-level array also needs the `gate.py` zero-tests rule, because no policy rule sees it.
- Chose to assert the named deny code per fixture, from a listed inventory, over a bare nonzero exit. A wrong rule firing is a defect. Cost: two edits per new fixture and expectations written by the policy author ([0002](docs/decisions/0002-assert-the-named-code-not-just-a-nonzero-exit.md)).
- Chose a letter-or-digit owner check over non-empty or a fixed format because whitespace and zero-width values pass "non-empty"; cost: `"x"` is a valid owner ([0003](docs/decisions/0003-owner-is-a-letter-or-digit-and-mutants-are-hand-picked.md)).
- Chose 20 hand-written single-change mutants over a mutation tool because each ties to a rule it must break; cost: coverage of those 20 edits only.

## Failure modes

- False pass, a rule deleted or flipped. The mutants "delete BUCKET_PUBLIC rule", "delete KIND_UNKNOWN rule", "delete TAG_OWNER_MISSING rule" and "flip ENDPOINT_PUBLIC deny to allow" catch it. Each must turn `verify.py` red.
- False pass, an allow-list or vocabulary widened: "add an unvetted model to the allowed list", "model prefix match instead of allowlist", "widen classifications with secret". Caught by the bad fixtures `model-not-allowed.json` and `missing-classification.json` plus the Rego unit tests.
- False pass, hidden characters in an owner: whitespace, zero-width, punctuation, symbols, combining marks. Caught by `whitespace-owner.json`, `zero-width-owner.json` and the three owner-regex mutants.
- False pass, an empty test run: `conftest verify` with zero tests. Caught by the nonzero-count check in `verify.py` and `tests/test_gate.py::test_verify_fails_when_unit_tests_are_empty`.
- False pass, an empty top-level array: zero tests run. Caught by `gate.py` (`GATE FAIL: zero policy tests evaluated`), the fixtures `bad/empty-array.json` and `.yaml`, and the mutant "zero evaluated tests passes". Run `make zero-tests`.
- False pass, a duplicate key: the parser keeps the last value before the policy runs. Caught by `gate.py` (`GATE FAIL: duplicate key`) for JSON and, with PyYAML installed, YAML. Run `make false-pass`.
- False fail, an over-tight policy: a valid config denied. Caught by `fixtures/good/` and `tests/test_hostile.py::test_valid_variant_passes`.
- False fail, a parse error reported as a policy verdict. Malformed JSON and YAML are expected as `ERROR`, not as a deny code. So a broken input path does not look like a policy decision.

## Prior art

- `open-policy-agent/conftest`: the tool that runs these policies against config files. This repo adds an inventory-driven fixture check and a mutation pass on top of it.
- `open-policy-agent/opa`: the Rego engine and language, with its own `opa test`. The unit tests here run through `conftest verify`.
- `bridgecrewio/checkov`: a scanner with a large built-in library of cloud-config checks. This repo is the reverse: seven invented rules over an invented schema, with the evidence that each rule can fail.
- NIST SP 800-53 Rev. 5 (AC-3, SC-28, CM-6): the control ids in the table are orientation pointers only, not a mapping or a claim.

Decision records are in [docs/decisions](docs/decisions/).

## Honesty Statement

- Every config, name, owner and model here is synthetic. This is not a production deployment and was never run against a real cloud account, a real Terraform plan or real data.
- Measured: the 20 fixtures get the verdict listed in `fixtures/expected.tsv`. The Rego unit tests pass. A ~7 MB input is still denied. The suite catches each of twenty specific single-change mutants.
- The figures above were measured with the local build whose `conftest --version` prints `Conftest: dev` and `OPA: 1.19.0`. CI pins conftest 0.71.1. The result on that pinned build is not measured locally.
- Not measured: fit with any real provider schema, and coverage of resource kinds or fields beyond the seven rules. Also not measured: behavior under conftest versions other than the one CI pins, and whether the allowed-model list or tag vocabulary matches any real organization.
- The control ids in the table are pointers for orientation only. This repo does not claim compliance with any framework.

## Limitations

- The config schema (`kind`, `public_access`, `encryption`, `tags`) is invented for this repo. It is not a real cloud provider format.
- Seven rules over two resource kinds. No Terraform plan parsing, no network or IAM rules.
- A file whose top level is an empty array holds no documents; plain `conftest test` exits 0 with no verdict. Run files through `gate.py`, which fails that case. Plain `conftest test` on its own still passes it.
- The mutation check applies twenty hand-picked changes. It shows the suite notices those changes, not that every possible change is covered.
- A JSON or YAML file that repeats a key (`public_access: true` then `public_access: false`) is resolved by the parser, last value wins, before any policy runs. `gate.py` rejects it; plain `conftest test` does not, and the YAML check needs PyYAML.
- `gate.py --selftest` runs one passing and one failing fixture, then the failing one with `--report-only`. It shows the wrapper still passes, denies and reports those cases, not that every rule works; the mutation check and unit tests cover the rules.
- The owner check requires a letter or digit. It does not check that the owner is a real team.
