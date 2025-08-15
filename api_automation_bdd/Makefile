VENV=.venv
PYTHON=python3
PIP=$(VENV)/bin/pip
BEHAVE=$(VENV)/bin/behave

.PHONY: setup test-all test-delivery test-education test-stocks clean

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install -U pip
	$(PIP) install -r requirements.txt

test-all: test-delivery test-education test-stocks

test-delivery:
	$(BEHAVE) domains/delivery/features -D env=dev -q | cat

test-education:
	$(BEHAVE) domains/education/features -D env=dev -q | cat

test-stocks:
	$(BEHAVE) domains/stock_market/features -D env=dev -q | cat

clean:
	rm -rf $(VENV) .pytest_cache .behave