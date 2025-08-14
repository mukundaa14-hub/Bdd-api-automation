# API BDD Automation (Python + Behave)

A production-style BDD test suite for public API endpoints using Behave, Requests, and JSON Schema validation. Targets `https://reqres.in` by default.

## Prerequisites
- Python 3.9+
- pip

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running the tests
- Default (uses config `default` env):
```bash
behave -D env=default
```

- Choose env from `config/config.yml` (e.g., `staging`):
```bash
behave -D env=staging
```

- Override base URL at runtime:
```bash
BASE_URL=https://reqres.in behave -D env=default
```

## Project structure
```
api-bdd-python/
  config/
    config.yml
  data/
    users/
      create_user.json
  features/
    steps/
      http_steps.py
    environment.py
    users.feature
    auth.feature
    errors.feature
  schemas/
    users/
      list_users_response.schema.json
      single_user_response.schema.json
      create_user_response.schema.json
  behave.ini
  requirements.txt
  README.md
  Makefile
```

## Notes
- Scenarios cover positive, negative, and contract validations.
- Add more schemas under `schemas/` and reference them in feature steps.
- Variables captured from responses can be reused in subsequent requests.