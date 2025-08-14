VENV=.venv
PYTHON=$(VENV)/bin/python
PIP=$(VENV)/bin/pip
BEHAVE=$(VENV)/bin/behave

.PHONY: install test lint clean

install:
	python -m venv $(VENV)
	. $(VENV)/bin/activate && $(PIP) install -r requirements.txt

test:
	$(BEHAVE) -D env=default

clean:
	rm -rf $(VENV) .pytest_cache .behave-reports reports || true