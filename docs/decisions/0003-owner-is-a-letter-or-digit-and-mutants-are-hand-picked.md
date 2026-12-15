# 0003: the owner tag must contain a letter or digit, and the mutation set is hand-picked and single-change

Status: accepted (2026-12-13)

## Context

A tag rule that checks only for a non-empty string accepts whitespace, zero-width characters and punctuation,
all of which satisfy "present" and carry no owner. The suite also needs a way to show its own checks bite.

## Decision

`valid_owner` requires `is_string(input.tags.owner)` and a Unicode letter or number match,
``regex.match(`[\p{L}\p{N}]`, input.tags.owner)``. Hidden characters are kept in fixtures as visible
escapes (`whitespace-owner.json`, `zero-width-owner.json`). `mutate.py` applies 19 single-change mutants to a
copy of `policy/` under `.tmp/`, confirms the unmodified copy passes first, requires each `old` text to occur
exactly once, and requires verify to fail on every mutant. Three mutants widen the owner regex to punctuation,
symbols and combining marks.

## Alternatives considered

- `tags.owner != ""`: accepts a space or a zero-width joiner. Lost; mutant "weaken owner check to non-empty only".
- A fixed owner format such as an email or team slug: ties the repo to one organisation's convention that
  nothing here can know. Lost; stated under Limitations as not checking that the owner is a real team.
- A general Rego mutation tool: none was used; each hand-written mutant names a requirement it must break,
  at the cost of covering only those 19 changes. Chosen for traceability.

## Consequences

- Any string containing one letter or digit passes, including `"x"`. The rule rejects emptiness and
  look-alike characters, not meaning.
- The mutation score shows the suite notices these nineteen edits, not a twentieth. The list is the author's.
- Each run of `mutate.py` shells out to conftest per mutant, so it is slower than `verify.py` alone and is a
  separate `make mutants` target.
