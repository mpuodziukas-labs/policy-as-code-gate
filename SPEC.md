# SPEC: policy-as-code-gate

Problem: show that Rego policies over synthetic infrastructure and AI-deployment configs deny known-bad configs by name and pass good ones, fail closed on hostile or empty input, and carry tests and a mutation self-check.

Audience: a reviewer who wants to run one command and see the result.

## Requirements (each is pass or fail)
- R1. A storage bucket whose `public_access` is not explicitly `false` is denied with `BUCKET_PUBLIC`.
- R2. A storage bucket without `encryption.enabled == true` is denied with `BUCKET_UNENCRYPTED`.
- R3. A model endpoint whose `public` is not explicitly `false` is denied with `ENDPOINT_PUBLIC`.
- R4. A model endpoint whose `model` is not in the allowed list is denied with `MODEL_NOT_ALLOWED`.
- R5. A bucket or endpoint without a `tags.owner` string containing at least one letter or digit is denied with `TAG_OWNER_MISSING`. Empty, whitespace-only and zero-width-only values count as missing.
- R6. A bucket or endpoint whose `tags.data_classification` is missing or not one of public, internal, confidential, restricted is denied with `TAG_CLASSIFICATION_INVALID`.
- R7. `python3 verify.py` runs `conftest verify`, then `conftest test` on every fixture listed in `fixtures/expected.tsv`, asserts each good fixture passes and each bad fixture is denied with its named code, prints `VERIFY N/N` as the last line, and exits 1 on any miss.
- R8. `python3 mutate.py` copies the policies to `.tmp/`, confirms an unmodified copy passes (control), then applies at least three single-change mutants (delete a rule, flip a deny to an allow, weaken an equality, and others) and asserts verify goes RED on each. Its last line is `mutants killed K/K`.
- R9. verify exits nonzero if `expected.tsv` is empty, has a malformed row, or a fixture file is not listed in it.
- R10. An input whose `kind` is not `storage_bucket` or `model_endpoint` (empty file, `{}`, null, a scalar, a mistyped or unicode-padded kind) is denied with `KIND_UNKNOWN`. A missing `name` must not silence any other rule.
- R11. An unparseable file (truncated JSON, malformed YAML) makes conftest exit nonzero with an error message and no verdict; verify records that as the expected outcome `ERROR`. A ~7 MB public bucket is still denied.

## Out of scope
Real cloud provider schemas, Terraform plan parsing, any real data.

## Steelman (what this does NOT prove)
A skeptical reviewer would say: the input schema is invented, so nothing here shows the rules work against a real provider format or a real Terraform plan; one author wrote the policies, the fixtures and the mutants, so they share blind spots, and a mutant set chosen by the author proves the suite catches those nineteen changes, not that it catches the twentieth; seven rules over two resource kinds is a small surface; every verdict is a pure function of one parsed document, so the repo says nothing about drift between a deployed resource and its declared config, about cross-resource rules, or about a parser that resolves a duplicate key before the policy sees it (`gate.py` rejects that case; plain `conftest test` does not); and a green `VERIFY 39/39` shows the fixtures were classified as written, not that the written expectations are the right policy for any organization.

## Pre-mortem (three ways it fails in real use)
- A real config uses a different shape (`kind` spelled differently, nested resources, a list of resources in one file). The fail-closed `KIND_UNKNOWN` rule denies it, which is safe, but a team that sees only denials will loosen the rule to get green and lose the protection. Mitigation: the denial names the cause, and R10 tests keep the loosening visible.
- A duplicate key or a parser quirk hides a bad value before Rego runs (`public_access: true` then `public_access: false` resolves to `false`). Plain conftest cannot see it. Mitigation: `gate.py` rejects a repeated key before conftest runs; the YAML check needs PyYAML.
- The pinned conftest or OPA version changes rule semantics (the `not input.kind in set` form behaved differently from a helper rule on `{}` here, which is how an empty input first slipped through). A version bump can reopen a fail-open path. Mitigation: CI pins one conftest release by sha256, and the fixtures for empty and mistyped input run on every build.

## Verification steps

| step | command | what it proves |
|---|---|---|
| policy and fixtures | `python3 verify.py` | R1 to R7, R9 to R11: every good fixture passes and every bad fixture is denied with its named code, last line `VERIFY N/N` |
| test suite | `make test` | verify plus the pytest wrapper pass on the working tree and in a fresh clone |
| mutation pass | `make mutants` | R8: each single-change mutant turns verify red, exit 0 only when all are killed |
| verdict recompute | `make regen` | no tracked output exists, so a clean clone stays clean after every verdict is recomputed |
