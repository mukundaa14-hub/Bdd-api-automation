from __future__ import annotations

import logging
from typing import Any, Dict

import responses
from behave import fixture, use_fixture

from .config_loader import load_config
from .logging_setup import configure_logging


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


def after_all(context: Any) -> None:
	pass