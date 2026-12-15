# Control table

Each row maps to one NIST AI RMF 1.0 subcategory. "Maps to" is the author's orientation, not a review by any assessor, and not a claim of compliance. The repo checks config files, not an AI system, so the fit is loose by nature. Every command was run on the local build (`Conftest: dev`, `OPA: 1.19.0`) from the repo root. "Expected output" quotes the real last line.

| control | NIST AI RMF id | what it checks | command | expected output |
|---|---|---|---|---|
| C1 Rego unit tests run and pass, with a nonzero count | MEASURE 2.1 | the 29 unit tests, named by requirement number, all pass | `make unit` | `29 tests, 29 passed, 0 warnings, 0 failures, 0 exceptions, 0 skipped` |
| C2 Every fixture gets its listed verdict | MEASURE 2.3 | 20 fixtures plus unit run plus one ~7 MB input; each bad fixture is denied with its named code, each good one passes | `make regen` | `VERIFY 43/43` |
| C3 Hostile inputs fail closed | MEASURE 2.7 | 67 hostile and extra-mutant cases (type confusion, hidden characters, arrays, multi-document YAML, unparseable files) | `make hostile` | `67 passed in 2.20s` |
| C4 Mutants are caught | MEASURE 1.2 | 20 single-change edits to the policies and to `gate.py` each turn verify red | `make mutants` | `mutants killed 20/20` |
| C5 Zero evaluated tests fails the gate | MEASURE 2.5 | an empty top-level array runs no policy test, so `gate.py` exits 1 with `GATE FAIL: zero policy tests evaluated` | `make zero-tests` | `exit=1` |
| C6 Full suite in one command | GOVERN 4.3 | verify plus the pytest wrapper, as CI runs them | `make test` | `75 passed in 58.35s` |
| C7 Known false pass stays recorded | MAP 2.3 | a duplicate key (`true` then `false`) is resolved by the parser, so the gate sees a clean document | `make false-pass` | `exit=0` |
| C8 Known false fail stays recorded | MANAGE 1.3 | a numeric `tags.owner` is denied with `TAG_OWNER_MISSING` | `make false-fail` | `exit=1` |

Rows C7 and C8 do not show the gate working. They show where it is wrong, so the gap is a command and not a sentence. The seconds in C3 and C6 vary by run. Truncated JSON erroring loudly is checked inside C2 (`make bad-parse` prints it alone).
