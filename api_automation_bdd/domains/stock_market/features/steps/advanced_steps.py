from __future__ import annotations

from typing import Any, Dict

import responses
from behave import when, then

from framework.schema_validator import validate_json_schema


@then("the stock quote response should have a valid schema")
def step_validate_quote_schema(context):
	assert context.last_response.json is not None
	schema: Dict[str, Any] = {
		"type": "object",
		"required": ["symbol", "price"],
		"properties": {
			"symbol": {"type": "string"},
			"price": {"type": "number", "minimum": 0},
		},
	}
	validate_json_schema(context.last_response.json, schema)


@when("I place the stock order and it is rejected")
def step_place_rejected(context):
	base = context.stock_client.client.base_url
	context.http_mock.add(
		responses.POST,
		f"{base}/orders",
		json={"order_id": None, "accepted": False, "reason": "MinQty"},
		status=400,
	)
	context.last_response = context.stock_client.place_order(context.stock_order_payload)