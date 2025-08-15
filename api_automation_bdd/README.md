# Python BDD API Automation (Behave)

Three independent domain projects (delivery, education, stock market) share a core framework for API testing with Behave.

## Quick start

```bash
cd /workspace/api_automation_bdd
make setup
make test-all
```

Run a single domain:
```bash
make test-delivery
make test-education
make test-stocks
```

Pass environment and log level (defaults: env=dev, INFO):
```bash
.venv/bin/behave domains/delivery/features -D env=dev -D log_level=DEBUG
```

## Structure
- `framework/`: shared utilities (config, HTTP client, logging, BDD hooks)
- `config/`: YAML configs per environment
- `domains/<domain>/features`: feature files and environment hooks
- `domains/<domain>/steps`: step definitions
- `domains/<domain>/clients`: domain API clients

All HTTP calls are mocked with `responses`, so tests are deterministic and offline.