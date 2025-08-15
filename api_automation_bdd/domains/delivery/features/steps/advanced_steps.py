from __future__ import annotations

from typing import Any, Dict

import responses
from behave import when, then, given

from framework.schema_validator import validate_json_schema


@given('a delivery order does not exist with id "{order_id}"')
def step_given_missing_order(context, order_id: str):
	base = context.delivery_client.client.base_url
	context.http_mock.add(
		responses.GET,
		f"{base}/orders/{order_id}",
		json={"error": "not_found", "message": "Order not found"},
		status=404,
	)


@then("the response json should match the delivery order schema")
def step_validate_schema(context):
	assert context.last_response.json is not None
	schema: Dict[str, Any] = {
		"type": "object",
		"required": ["id", "status", "items"],
		"properties": {
			"id": {"type": "string"},
			"status": {"type": "string", "enum": ["ready", "created", "delivered"]},
			"items": {
				"type": "array",
				"items": {
					"type": "object",
					"required": ["item", "quantity"],
					"properties": {
						"item": {"type": "string"},
						"quantity": {"type": "integer", "minimum": 1},
					},
				},
			},
		},
	}
	validate_json_schema(context.last_response.json, schema)