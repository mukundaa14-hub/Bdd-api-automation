from __future__ import annotations

import logging
from typing import Any, Dict

import responses
from behave import fixture, use_fixture

from .config_loader import load_config
from .logging_setup import configure_logging
from .attachments import attach_text, attach_json, attach_screenshot_from_text


@fixture
def mocked_responses_fixture(context: Any, *args: Any, **kwargs: Any):
	with responses.RequestsMock(assert_all_requests_are_fired=False) as rsps:
		context.http_mock = rsps
		yield rsps


def before_all(context: Any) -> None:
	params: Dict[str, Any] = getattr(context, "config").userdata or {}
	configure_logging(params.get("log_level"))
	context.test_env = params.get("env", "dev")
	context.config_data = load_config(context.test_env)
	logging.getLogger(__name__).info("Loaded config for env=%s", context.test_env)
	use_fixture(mocked_responses_fixture, context)


def before_scenario(context: Any, scenario: Any) -> None:
	# Reset per scenario to avoid leftover mocks affecting subsequent scenarios
	if hasattr(context, "http_mock"):
		context.http_mock.reset()
	context.last_response = None


def after_all(context: Any) -> None:
	pass


def after_step(context: Any, step: Any) -> None:
	if getattr(step, "status", "") != "failed":
		return
	resp = getattr(context, "last_response", None)
	if not resp:
		attach_text("No response captured", "context.last_response is missing")
		return
	# Attach request details
	req_summary = [
		f"{resp.request_method} {resp.request_url}",
		"Request Headers:",
		"\n".join([f"  {k}: {v}" for k, v in (resp.request_headers or {}).items()]) or "  <none>",
		"Request Body:",
		(resp.request_body_text or "  <none>"),
	]
	attach_text("Request", "\n".join(req_summary))
	# Attach response details
	res_summary = [
		f"Status: {resp.status_code}",
		"Response Headers:",
		"\n".join([f"  {k}: {v}" for k, v in (resp.headers or {}).items()]) or "  <none>",
	]
	attach_text("Response (summary)", "\n".join(res_summary))
	if resp.json is not None:
		attach_json("Response JSON", resp.json)
	else:
		attach_text("Response Body", resp.text or "")
	# Screenshot-like attachment from consolidated text
	full_text = "\n".join([
		"REQUEST:", "\n".join(req_summary),
		"",
		"RESPONSE:", "\n".join(res_summary),
		"",
		"BODY:", (resp.text or "<no body>")
	])
	attach_screenshot_from_text("Failure Screenshot", full_text)