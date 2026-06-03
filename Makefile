.PHONY: install test lint type cov regression perf ship clean new-mutation

PY := python

install:
	$(PY) -m pip install -e ".[dev]"

test:
	$(PY) -m pytest

cov:
	$(PY) -m pytest --cov=workflow_mutation --cov-report=term-missing --cov-report=html

lint:
	$(PY) -m ruff check workflow_mutation tests
	$(PY) -m ruff format --check workflow_mutation tests

format:
	$(PY) -m ruff format workflow_mutation tests
	$(PY) -m ruff check --fix workflow_mutation tests

type:
	$(PY) -m mypy workflow_mutation

regression:
	$(PY) -m pytest tests/regression -v

perf:
	$(PY) -m pytest tests/performance -v

ship: lint type test
	@echo "ready to ship"

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov build dist *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +

new-mutation:
ifndef NAME
	$(error usage: make new-mutation NAME=my_mutation_name)
endif
	@$(PY) scripts/scaffold_mutation.py $(NAME)
