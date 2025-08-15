from __future__ import annotations

import json
from typing import Any, Dict, List

import responses
from behave import given, when, then


def _table_to_items(table) -> List[Dict[str, Any]]:
	items: List[Dict[str, Any]] = []
	for row in table:
		items.append({
			"item": row["item"],
			"quantity": int(row["quantity"]),
		})
	return items


@given('a delivery order exists with id "{order_id}"')
def step_mock_existing_order(context, order_id: str):
	base = context.delivery_client.client.base_url
	context.http_mock.add(
		responses.GET,
		f"{base}/orders/{order_id}",
		json={"id": order_id, "status": "ready", "items": []},
		status=200,
	)


@when('I fetch the delivery order by id "{order_id}"')
def step_fetch_order(context, order_id: str):
	context.last_response = context.delivery_client.get_order(order_id)


@given("I prepare a delivery order payload")
def step_prepare_order_payload(context):
	items = _table_to_items(context.table)
	context.order_payload = {"items": items}
	base = context.delivery_client.client.base_url
	context.http_mock.add(
		responses.POST,
		f"{base}/orders",
		json={"id": "ORD-NEW", "status": "created"},
		status=201,
	)


@when("I create the delivery order")
def step_create_order(context):
	context.last_response = context.delivery_client.create_order(context.order_payload)


@then("the response status should be {code:d}")
def step_assert_status(context, code: int):
	assert context.last_response.status_code == code, context.last_response.text


@then('the response json should have key "{key}" with value "{value}"')
def step_assert_json_key(context, key: str, value: str):
	assert context.last_response.json is not None, "Response JSON is None"
	assert str(context.last_response.json.get(key)) == value