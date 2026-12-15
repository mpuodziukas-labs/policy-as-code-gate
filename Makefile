PYTHON ?= python3

.PHONY: version test mutants regen unit hostile bad-parse false-pass false-fail

# prints the tool build the numbers below come from
version:
	@conftest --version

# what CI runs, minus the mutation pass: conftest verify, every fixture, then the pytest wrapper
test: version
	$(PYTHON) verify.py
	$(PYTHON) -m pytest tests/ -q -p no:cacheprovider

# applies each single-change mutant to a copy of the policies; exit 0 only if all are killed
mutants:
	$(PYTHON) mutate.py

# no generated file is tracked: recompute every verdict from policy and fixtures and fail on any drift
regen: version
	$(PYTHON) verify.py

# the Rego unit tests alone; last line is the count
unit:
	conftest verify --no-color -p policy

# hostile-input cases and the extra mutants in the pytest file
hostile:
	$(PYTHON) -m pytest tests/test_hostile.py -q -p no:cacheprovider

# an unparseable file must error loudly (nonzero exit, no verdict)
bad-parse:
	-conftest test --no-color -p policy fixtures/bad/malformed.json; echo "exit=$$?"

# known false pass: an empty top-level array is accepted with zero tests run
false-pass:
	-conftest test --no-color -p policy examples/false-pass-empty-array.json; echo "exit=$$?"

# known false fail: a numeric owner id is denied by the owner rule
false-fail:
	-conftest test --no-color -p policy examples/false-fail-numeric-owner.yaml; echo "exit=$$?"
