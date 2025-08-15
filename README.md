# BDD API Automation (Python)

This project provides BDD-style automated API tests across multiple domains: e-commerce, booking, delivery, and education. A local mock server simulates realistic API behaviors including pagination, idempotency, validation errors, and simple rate-limiting.

## Stack
- Behave (BDD)
- Requests (HTTP)
- Flask mock server
- jsonschema, jmespath, Faker

## Quickstart
1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the test suite (this will auto-start the mock server):
```bash
behave -v | cat
```

3. Optional environment variables:
- `BASE_URL` (default: http://127.0.0.1:5001)
- `AUTH_TOKEN` (default: valid-token)

## Project Structure
- `src/mock_server/app.py`: Flask mock API server for all domains
- `features/*.feature`: BDD scenarios
- `features/steps/*_steps.py`: Step definitions per domain
- `features/environment.py`: Test environment setup/teardown (starts the mock server)

## Notes
- The mock server enforces simple auth via `Authorization: Bearer <token>`.
- Some endpoints implement idempotency using the `Idempotency-Key` header.
- Rate-limiting example included on select endpoints.