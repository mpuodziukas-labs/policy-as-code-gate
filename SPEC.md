# SPEC: policy-as-code-gate

Problem: show that Rego policies over synthetic infrastructure and AI-deployment configs deny known-bad configs by name and pass good ones, with tests and a mutation self-check.

Audience: a reviewer who wants to run one command and see the result.

## Requirements (each is pass or fail)
- R1. A storage bucket whose `public_access` is not explicitly `false` is denied with `BUCKET_PUBLIC`.
- R2. A storage bucket without `encryption.enabled == true` is denied with `BUCKET_UNENCRYPTED`.
- R3. A model endpoint whose `public` is not explicitly `false` is denied with `ENDPOINT_PUBLIC`.
- R4. A model endpoint whose `model` is not in the allowed list is denied with `MODEL_NOT_ALLOWED`.
- R5. A bucket or endpoint without a non-empty `tags.owner` is denied with `TAG_OWNER_MISSING`.
- R6. A bucket or endpoint whose `tags.data_classification` is missing or not one of public, internal, confidential, restricted is denied with `TAG_CLASSIFICATION_INVALID`.
- R7. `python3 verify.py` runs `conftest verify`, then `conftest test` on every fixture listed in `fixtures/expected.tsv`, asserts each good fixture passes and each bad fixture is denied with its named code, prints `VERIFY N/N` as the last line, and exits 1 on any miss.
- R8. `python3 mutate.py` copies the policies to `.tmp/`, deletes one deny rule, and asserts verify goes RED on the copy; an unmodified copy must pass first (control).
- R9. verify exits nonzero if `expected.tsv` is empty or a fixture file is not listed in it.

## Out of scope
Real cloud provider schemas, Terraform plan parsing, any real data.

## Steelman (why this proves little)
- The input schema is invented, so it does not show fit with a real provider format.
- Policies and fixtures were written by one author, so they share blind spots.
- Six rules is a small surface.

## Pre-mortem (how it fails in front of a screener)
- A fixture is denied for the wrong reason: mitigated by checking the named code, not just the exit code.
- A mutation weakens nothing real: mitigated by running a control first and requiring the mutant to go RED.
- An empty fixture list reports success: mitigated by R9.
