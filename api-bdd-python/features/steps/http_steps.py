import json
import time
from pathlib import Path
from string import Template
from typing import Any, Dict, Optional, Union

import requests
from behave import given, when, then, step
from jsonschema import Draft7Validator, validate
from jsonschema.exceptions import ValidationError
from jsonpath_ng.ext import parse as jsonpath_parse


# --------------
# Helper functions
# --------------

def _project_root(context) -> Path:
	return context.project_root


def _render(text: str, variables: Dict[str, Any]) -> str:
	template = Template(text)
	return template.safe_substitute(variables)


def _load_json_file(path: Union[str, Path]) -> Any:
	file_path = Path(path)
	with open(file_path, "r", encoding="utf-8") as f:
		return json.load(f)


def _load_schema(root: Path, relative_schema_path: str) -> Dict[str, Any]:
	schema_path = (root / "schemas" / relative_schema_path) if not relative_schema_path.startswith("/") else Path(relative_schema_path)
	with open(schema_path, "r", encoding="utf-8") as f:
		return json.load(f)


def _jsonpath_query(data: Any, expression: str):
	jsonpath_expr = jsonpath_parse(expression)
	matches = [match.value for match in jsonpath_expr.find(data)]
	return matches


def _send_request(context, method: str, path: str) -> requests.Response:
	method_upper = method.upper()
	interpolated_path = _render(path, context.vars)
	url = f"{context.base_url}{interpolated_path}"

	headers = {**context.session.headers, **context.request_headers}
	request_kwargs: Dict[str, Any] = {
		"headers": headers,
		"params": context.query_params or None,
		"timeout": context.timeout_seconds,
	}
	if context.request_body is not None:
		request_kwargs["json"] = context.request_body

	context.logger.debug(f"Request: {method_upper} {url}")
	context.logger.debug(f"Headers: {headers}")
	if context.query_params:
		context.logger.debug(f"Query: {context.query_params}")
	if context.request_body is not None:
		context.logger.debug(f"Body: {json.dumps(context.request_body, ensure_ascii=False)}")

	start = time.perf_counter()
	response = context.session.request(method_upper, url, **request_kwargs)
	elapsed = (time.perf_counter() - start) * 1000.0

	context.response = response
	context.elapsed_ms = int(elapsed)
	context.response_json = None
	try:
		context.response_json = response.json()
	except ValueError:
		context.response_json = None

	context.logger.info(f"Response: {response.status_code} in {context.elapsed_ms} ms")
	return response


# --------------
# Given steps
# --------------

@given("I reset the request state")
def step_reset_state(context):
	context.request_headers = {}
	context.request_body = None
	context.query_params = {}


@given('I set request header "{name}" to "{value}"')
def step_set_header(context, name: str, value: str):
	context.request_headers[name] = _render(value, context.vars)


@given("I clear request headers")
def step_clear_headers(context):
	context.request_headers = {}


@given("I set request headers:")
def step_set_headers_table(context):
	for row in context.table:
		name = row["name"]
		value = _render(row["value"], context.vars)
		context.request_headers[name] = value


@given('I set query param "{name}" to "{value}"')
def step_set_query_param(context, name: str, value: str):
	context.query_params[name] = _render(value, context.vars)


@given("I set query params:")
def step_set_query_params_table(context):
	for row in context.table:
		name = row["name"]
		value = _render(row["value"], context.vars)
		context.query_params[name] = value


@given('I set bearer token to "{token}"')
def step_set_bearer_token_literal(context, token: str):
	context.request_headers["Authorization"] = f"Bearer {_render(token, context.vars)}"


@given('I set bearer token from variable "{var_name}"')
def step_set_bearer_token_variable(context, var_name: str):
	token = context.vars.get(var_name)
	assert token, f"Variable '{var_name}' not found to set bearer token"
	context.request_headers["Authorization"] = f"Bearer {token}"


@given('I set request body from file "{relative_path}"')
def step_set_body_from_file(context, relative_path: str):
	root = _project_root(context)
	file_path = (root / relative_path) if not relative_path.startswith("/") else Path(relative_path)
	text = file_path.read_text(encoding="utf-8")
	text = _render(text, context.vars)
	context.request_body = json.loads(text)


@given("I set request body:")
@given("I set request body")
def step_set_body_from_docstring(context):
	assert context.text is not None, "This step requires a docstring body"
	body_text = _render(context.text, context.vars)
	context.request_body = json.loads(body_text)


@given('I store current timestamp as "{var_name}"')
def step_store_timestamp(context, var_name: str):
	context.vars[var_name] = str(int(time.time()))


# --------------
# When steps
# --------------

@when('I send a {method} request to "{path}"')
def step_send_request(context, method: str, path: str):
	_send_request(context, method, path)


# --------------
# Then steps
# --------------

@then("the response status code is {status_code:d}")
@step("status code is {status_code:d}")
@step("status {status_code:d}")
def step_assert_status_code(context, status_code: int):
	assert context.response is not None, "No response available"
	actual = context.response.status_code
	assert actual == status_code, f"Expected status {status_code}, got {actual}. Body: {context.response.text}"


@then('the response header "{name}" contains "{expected}"')
def step_assert_header_contains(context, name: str, expected: str):
	assert context.response is not None, "No response available"
	header_value = context.response.headers.get(name)
	assert header_value is not None, f"Header '{name}' not present"
	assert expected in header_value, f"Expected '{expected}' in header '{name}', got '{header_value}'"


@then("the response time is less than {max_ms:d} ms")
def step_assert_response_time(context, max_ms: int):
	assert context.elapsed_ms is not None
	assert context.elapsed_ms < max_ms, f"Response took {context.elapsed_ms} ms, expected < {max_ms} ms"


@then('the response json matches schema "{schema_path}"')
def step_match_schema(context, schema_path: str):
	assert context.response_json is not None, "Response body is not JSON"
	schema = _load_schema(_project_root(context), schema_path)
	try:
		validate(instance=context.response_json, schema=schema, cls=Draft7Validator)
	except ValidationError as e:
		raise AssertionError(f"JSON schema validation failed: {e.message}\nPath: {'/'.join([str(p) for p in list(e.path)])}\nValidator: {e.validator}\nSchema path: {'/'.join([str(p) for p in list(e.schema_path)])}")


@then('the response json at "{jsonpath}" equals {expected}')
def step_jsonpath_equals_literal(context, jsonpath: str, expected: str):
	assert context.response_json is not None, "Response body is not JSON"
	matches = _jsonpath_query(context.response_json, jsonpath)
	assert matches, f"No match for jsonpath: {jsonpath}"
	value = matches[0]
	# Attempt to parse expected as JSON; fallback to string
	try:
		expected_value = json.loads(expected)
	except Exception:
		expected_value = expected
	assert value == expected_value, f"At {jsonpath}, expected {expected_value}, got {value}"


@then('the response json at "{jsonpath}" contains "{expected_substring}"')
def step_jsonpath_contains(context, jsonpath: str, expected_substring: str):
	assert context.response_json is not None, "Response body is not JSON"
	matches = _jsonpath_query(context.response_json, jsonpath)
	assert matches, f"No match for jsonpath: {jsonpath}"
	value = str(matches[0])
	assert expected_substring in value, f"At {jsonpath}, expected to contain '{expected_substring}', got '{value}'"


@then('the response json has path "{jsonpath}"')
def step_jsonpath_exists(context, jsonpath: str):
	assert context.response_json is not None, "Response body is not JSON"
	matches = _jsonpath_query(context.response_json, jsonpath)
	assert matches, f"Expected path to exist: {jsonpath}"


@then('the array at json path "{jsonpath}" has length {expected_len:d}')
def step_jsonpath_length(context, jsonpath: str, expected_len: int):
	assert context.response_json is not None, "Response body is not JSON"
	matches = _jsonpath_query(context.response_json, jsonpath)
	assert matches, f"No match for jsonpath: {jsonpath}"
	array_value = matches[0]
	assert isinstance(array_value, list), f"Value at {jsonpath} is not an array"
	assert len(array_value) == expected_len, f"Expected length {expected_len}, got {len(array_value)}"


@then('store "{jsonpath}" as "{var_name}"')
@step('I store "{jsonpath}" as "{var_name}"')
@step('store {jsonpath} as {var_name}')
def step_store_var(context, jsonpath: str, var_name: str):
	assert context.response_json is not None, "Response body is not JSON"
	matches = _jsonpath_query(context.response_json, jsonpath)
	assert matches, f"No match for jsonpath: {jsonpath}"
	context.vars[var_name] = matches[0]
	context.logger.info(f"Stored variable: {var_name} = {context.vars[var_name]}")