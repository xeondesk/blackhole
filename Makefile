.PHONY: all test coverage lint deps release clean

PYTHON ?= python3
PIP ?= pip3

all:
	$(PYTHON) script/makeBlackhole.py

test: deps
	$(PYTHON) -m unittest discover -s tests

coverage: deps
	$(PYTHON) -m coverage run -m unittest discover -s tests
	$(PYTHON) -m coverage report

lint: deps
	$(PYTHON) -m flake8 src script tests

deps:
	$(PIP) install -r requirements.txt

release:
	release-it

clean:
	rm -rf __pycache__ .pytest_cache .coverage htmlcov *.pyc
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
