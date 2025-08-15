VENV=.venv
PYTHON=python3
PIP=$(VENV)/bin/pip
BEHAVE=$(VENV)/bin/behave
ALLURE_DIR=allure-results

.PHONY: setup test-all test-delivery test-education test-stocks clean allure-report

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install -U pip
	$(PIP) install -r requirements.txt

$(ALLURE_DIR):
	@mkdir -p $(ALLURE_DIR)

behave_run = $(BEHAVE) $1 -D env=dev -q -f allure_behave.formatter:AllureFormatter -o $(ALLURE_DIR) | cat

test-all: $(ALLURE_DIR) test-delivery test-education test-stocks

test-delivery: $(ALLURE_DIR)
	$(call behave_run,domains/delivery/features)

test-education: $(ALLURE_DIR)
	$(call behave_run,domains/education/features)

test-stocks: $(ALLURE_DIR)
	$(call behave_run,domains/stock_market/features)

allure-report:
	@echo "Allure results available in $(ALLURE_DIR). Use your CI or local Allure command to generate HTML."

clean:
	rm -rf $(VENV) .pytest_cache .behave $(ALLURE_DIR)