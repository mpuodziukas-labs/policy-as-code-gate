# 0002: every bad fixture is checked for its own deny code, from an inventory that must match the disk

Status: accepted (2026-12-13)

## Context

A gate that only reports "something was denied" passes when the wrong rule fires, or when conftest errors for
an unrelated reason. A fixture directory that anyone can add files to drifts away from what is asserted.

## Decision

`fixtures/expected.tsv` lists every fixture with its expected outcome: `PASS`, a deny code such as
`BUCKET_PUBLIC`, or `ERROR` for unparseable input. `verify.py` runs `conftest test` on each and asserts the
named code appears for a bad fixture and that a good fixture has no denial. It fails when the list is empty,
a row is not two tab-separated fields, or a fixture on disk is not listed. The unit-test step requires a
nonzero test count with every test passed, so an empty run cannot pass. Unparseable files must make conftest
exit nonzero with an error and no verdict.

## Alternatives considered

- Assert only exit status per fixture: a fixture meant to break one rule would stay green if a different
  rule fired. Lost.
- Glob the fixtures and infer the expectation from the directory (good or bad): cannot say which code, and a
  new file is checked against a guess. Lost.
- Treat a parse error as a denial: it is not a verdict from the policy, and merging the two hides a broken
  input path. Lost; `ERROR` is its own expected outcome.

## Consequences

- Adding a fixture is two edits (file and row), by design. The cost is friction when contributing.
- The expectations are written by the same author as the policies, so they share blind spots. The repo shows
  the fixtures were classified as written, not that the written expectation is the right policy.
- `tests/test_gate.py::test_verify_fails_when_unit_tests_are_empty` pins the empty-run guard, and the
  mutants delete a rule outright to prove the named-code check goes red.
