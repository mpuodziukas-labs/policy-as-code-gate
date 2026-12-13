PYTHON ?= python3

.PHONY: test mutants regen

# what CI runs, minus the mutation pass: conftest verify, every fixture, then the pytest wrapper
test:
	$(PYTHON) verify.py
	$(PYTHON) -m pytest tests/ -q -p no:cacheprovider

# applies each single-change mutant to a copy of the policies; exit 0 only if all are killed
mutants:
	$(PYTHON) mutate.py

# no generated file is tracked: recompute every verdict from policy and fixtures and fail on any drift
regen:
	$(PYTHON) verify.py
