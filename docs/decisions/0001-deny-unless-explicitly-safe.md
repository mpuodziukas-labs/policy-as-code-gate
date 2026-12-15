# 0001: deny unless a field is explicitly safe, and deny any kind the policy does not recognise

Status: accepted (2026-12-13)

## Context

A config gate fails open in two ways: a required field is absent and the rule that checks it never matches,
or the whole input is something no rule talks about (an empty file, `{}`, a scalar, a mistyped kind). In
both cases a deny-list style policy returns no denial, and no denial reads as a pass.

## Decision

Field rules are written as `not input.public_access == false`, so the rule fires when the field is false-y by
absence, by wrong type, or by wrong value, and passes only on an explicit `false`. The same shape is used for
`encryption.enabled == true`, the model allow-list and the tag rules. A separate rule in `policy/kind.rego`
denies any input whose `kind` is not in `tagged_kinds` with `KIND_UNKNOWN`, so input that matches no resource
rule is still denied. Messages name the resource through `object.get(input, "name", "<unnamed>")`, so a
missing `name` cannot make a rule undefined.

## Alternatives considered

- Deny when the field equals a bad value (`input.public_access == true`): the natural way to write it, and
  silent on a missing field or the string `"false"`. Lost; mutant "weaken equality: public_access == false to
  == true" shows the suite catches the change.
- Skip the catch-all and rely on the per-kind rules: `{}` and an empty file then pass. This is how an empty
  input first slipped through here, while the `not input.kind in set` form behaved differently from a helper
  rule (recorded in `SPEC.md` pre-mortem). Lost; mutant "delete KIND_UNKNOWN rule".
- Read `input.name` directly in messages: a nameless config would make the message undefined and the deny
  rule silently inapplicable. Lost; mutant "let a missing name silence the rules".

## Consequences

- Safe by default, noisy on real input: a config in a different shape is denied with `KIND_UNKNOWN`. A team
  that only sees denials may loosen the rule to reach green; the denial names the cause so the loosening is
  visible in review.
- The kind list is a hand-kept set. Adding a resource kind means adding it to `tagged_kinds` and writing its
  rules; mutant "widen tagged kinds with k8s_pod" checks that a kind with no rules cannot be added silently.
- An empty top-level array contains no documents, so conftest exits 0 with no verdict. This is a known
  hole, listed under Limitations and recorded as OPEN by the strict xfail `test_empty_array_is_not_a_pass`; the fix belongs in a
  pre-step, not in Rego.
