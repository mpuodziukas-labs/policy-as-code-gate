# Changelog

| Date | Change |
|---|---|
| 2026-11-25 | Initial: six Rego deny rules, unit tests, 8 fixtures, verify.py, mutate.py |
| 2026-11-25 | Fail closed on empty, mistyped and nameless input (KIND_UNKNOWN), stricter owner check, 10 mutants, hostile fixtures, MIT license, CI, pytest wrapper |
## 2026-12-16

- docs: first-screen if/then block, control map with OSCAL file, plainer README prose

## Unreleased
- feat: gate.py --report-only (runs every check, prints would-block line, exits 0); selftest 3/3; docs/control-map.md framework area map (2026-12-17)
- feat: gate.py --selftest (one planted pass, one planted fail), README top with CI badge, run command and Limitations line (2026-12-17)
- fix: gate.py rejects a repeated key in JSON and YAML before conftest runs (2026-12-15)
- docs: first screen shows the gate holding planted cases (2026-12-15)
- docs: shorter sentences in README, decision memo and risk brief (2026-12-15)
- docs: decision memo states its supporting arguments (2026-12-15)
- docs: decision records 0001-0003, trade-offs, failure modes, prior art (2026-12-15)
- docs: plain wording in README (2026-12-14)

## 2026-12-13

- docs: pinned conftest install and the build the figures were measured on

- ci: hash-locked test dependencies (--require-hashes) and SHA-pinned actions

## 2026-11-26 | SHA: 83931247 | fix: empty unit run fails verify, 19 mutants, hostile tests
## 2026-12-02 | fix: hidden characters in two fixtures written as visible escapes
## 2026-12-13 | feat: add make targets and spec for senior bar
- test: make targets and planted false pass and false fail under examples/ (2026-12-16)
- docs: decision memo, risk brief, control table, read-this-as block (2026-12-16)
- docs: print tool version in make test and regen, state it in docs, limits first (2026-12-16)
- fix: zero evaluated tests fails the gate, gate.py wrapper, mutant 20 (2026-12-16)
- docs: command for every number, selftest entry point, zero-tests wording (2026-12-16)
