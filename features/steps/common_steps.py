import json
import os
import re
import hashlib
from urllib.parse import urlencode

import jmespath
import requests
from behave import given, when, then, step


INTERP_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def interpolate(text: str, stash: dict) -> str:
	if not isinstance(text, str):
		return text
	if not stash:
		return text
	def repl(m):
		name = m.group(1)
		if name == "hash" and stash.get("__idem_key__"):
			return hashlib.sha256(stash["__idem_key__"].encode("utf-8")).hexdigest()[:8].upper()
		return str(stash.get(name, m.group(0)))
	return INTERP_RE.sub(repl, text)


def _headers(context):
	headers = getattr(context, "headers", {}) or {}
	if "Authorization" not in headers and getattr(context, "auth_token", None):
		headers["Authorization"] = f"Bearer {context.auth_token}"
	return headers


@given("I use base URL")
def use_base_url(context):
	assert getattr(context, "base_url", None), "base_url not set"


@given("I set Authorization header")
def set_auth_header(context):
	context.headers = _headers(context)


@when('I GET "{path}"')
@when('I GET "{path}" with query params')
@when('I GET "{path}" with query params:')
def when_get(context, path):
	params = {}
	if context.table:
		params = {row[0].strip(): interpolate(row[1].strip(), getattr(context, "stash", {})) for row in context.table}
	url = f"{context.base_url}{interpolate(path, getattr(context, 'stash', {}))}"
	resp = requests.get(url, headers=_headers(context), params=params or None, timeout=5)
	context.response = resp


@when('I POST "{path}"')
def when_post_simple(context, path):
	url = f"{context.base_url}{interpolate(path, getattr(context, 'stash', {}))}"
	resp = requests.post(url, headers=_headers(context), timeout=5)
	context.response = resp


@when('I POST "{path}" with json body')
@when('I POST "{path}" with json body:')
def when_post_with_body(context, path):
	body = json.loads(interpolate(context.text, getattr(context, 'stash', {}))) if context.text else None
	url = f"{context.base_url}{interpolate(path, getattr(context, 'stash', {}))}"
	resp = requests.post(url, headers=_headers(context), json=body, timeout=5)
	context.response = resp


@when('I POST "{path}" with headers')
@when('I POST "{path}" with headers:')
def when_post_with_headers(context, path):
	headers = _headers(context)
	last_idem = None
	for row in context.table:
		key = row[0].strip()
		val = interpolate(row[1].strip(), getattr(context, 'stash', {}))
		headers[key] = val
		if key.lower() == "idempotency-key":
			last_idem = val
	if not hasattr(context, "stash"):
		context.stash = {}
	context.stash["__idem_key__"] = last_idem
	context._pending_post = {"path": path, "headers": headers}


@when("with json body")
@when("with json body:")
@when("And with json body")
@when("And with json body:")
def add_body_to_previous_post(context):
	pending = getattr(context, "_pending_post", None)
	assert pending, "No pending POST with headers"
	body = json.loads(interpolate(context.text, getattr(context, 'stash', {}))) if context.text else None
	url = f"{context.base_url}{interpolate(pending['path'], getattr(context, 'stash', {}))}"
	headers = dict(pending.get("headers", {}))
	idem = getattr(context, "stash", {}).get("__idem_key__")
	if idem:
		headers["Idempotency-Key"] = idem
	resp = requests.post(url, headers=headers, json=body, timeout=5)
	context.response = resp
	context._pending_post = None


@then("the response code should be {code:d}")
def assert_status(context, code):
	assert context.response.status_code == code, f"Expected {code}, got {context.response.status_code}, body={context.response.text}"


@then('the response should have json at "{path}" with length {size:d}')
def assert_json_length(context, path, size):
	data = context.response.json()
	value = jmespath.search(path, data)
	assert isinstance(value, list), f"Expected list at {path}, got {type(value)}"
	assert len(value) == size, f"Expected length {size}, got {len(value)}"


@then('the response json at "{path}" should be a number')
@then('the response json at "{path}" should be an integer')
def assert_json_number(context, path):
	data = context.response.json()
	value = jmespath.search(path, data)
	assert isinstance(value, (int, float)), f"Expected number at {path}, got {type(value)}"


@then('the response json at "{path}" should equal "{expected}"')
def assert_json_equals(context, path, expected):
	data = context.response.json()
	value = jmespath.search(path, data)
	expected = interpolate(expected, getattr(context, 'stash', {}))
	assert value == expected, f"Expected {expected} at {path}, got {value}"


@then('the response json at "{path}" should not equal "{expected}"')
def assert_json_not_equals(context, path, expected):
	data = context.response.json()
	value = jmespath.search(path, data)
	expected = interpolate(expected, getattr(context, 'stash', {}))
	assert value != expected, f"Did not expect {expected} at {path}"


@then('save json path "{path}" as "{key}"')
def save_json_value(context, path, key):
	if not hasattr(context, "stash"):
		context.stash = {}
	data = context.response.json()
	value = jmespath.search(path, data)
	context.stash[key] = value


@then('the response json at "{path}" should be {expected:d}')
@then('the response json at "{path}" should be "{expected}"')
def assert_json_should_be(context, path, expected):
	data = context.response.json()
	value = jmespath.search(path, data)
	expected = interpolate(expected, getattr(context, 'stash', {}))
	assert value == expected, f"Expected {expected} at {path}, got {value}"


# ----- Booking helpers -----
@given('I search any valid booking offer and save one as "{key}"')
def search_any_booking_offer(context, key):
	pairs = [("NYC", "SFO"), ("LON", "PAR"), ("DEL", "BLR")]
	from datetime import datetime, timedelta
	base = datetime.utcnow()
	found = None
	for origin, dest in pairs:
		for days_ahead in range(1, 61):
			start_dt = base + timedelta(days=days_ahead)
			end_dt = start_dt + timedelta(days=2)
			payload = {
				"origin": origin,
				"destination": dest,
				"start_date": start_dt.isoformat() + "Z",
				"end_date": end_dt.isoformat() + "Z",
			}
			resp = requests.post(f"{context.base_url}/booking/search", headers=_headers(context), json=payload, timeout=5)
			if resp.status_code == 200 and resp.json().get("items"):
				found = resp.json()["items"][0]["offer_id"]
				break
		if found:
			break
	assert found, "No booking offers found across test windows"
	if not hasattr(context, "stash"):
		context.stash = {}
	context.stash[key] = found


# ----- Delivery helpers -----
@given("I have created a delivery shipment")
def have_created_delivery_shipment(context):
	quote = requests.post(f"{context.base_url}/delivery/quotes", headers=_headers(context), json={"weight_kg": 1, "distance_km": 10}, timeout=5).json()
	shipment = requests.post(
		f"{context.base_url}/delivery/shipments",
		headers=_headers(context),
		json={"quote_id": quote["quote_id"], "address": {"line1": "X", "zip": "00000"}},
		timeout=5,
	).json()
	if not hasattr(context, "stash"):
		context.stash = {}
	context.stash["shipment_id"] = shipment["shipment_id"]


# ----- Education helpers -----
@given('I enroll in prerequisite course "{course_id}"')
def enroll_prereq(context, course_id):
	resp = requests.post(
		f"{context.base_url}/education/enrollments",
		headers=_headers(context),
		json={"course_id": course_id, "student": {"name": "Bob"}},
		timeout=5,
	)
	assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
	enrollment_id = resp.json()["enrollment_id"]
	if not hasattr(context, "stash"):
		context.stash = {}
	context.stash["enrollment_id"] = enrollment_id