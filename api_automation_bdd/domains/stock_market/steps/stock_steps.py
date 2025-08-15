from __future__ import annotations

from typing import Any, Dict

import responses
from behave import given, when, then


@given('a stock quote exists for symbol "{symbol}"')
def step_mock_quote(context, symbol: str):
	base = context.stock_client.client.base_url
	context.http_mock.add(
		responses.GET,
		f"{base}/quotes/{symbol}",
		json={"symbol": symbol, "price": 150.25},
		status=200,
	)


@when('I fetch the stock quote for symbol "{symbol}"')
def step_fetch_quote(context, symbol: str):
	context.last_response = context.stock_client.get_quote(symbol)


@given("I prepare a stock order payload")
def step_prepare_stock_order(context):
	row = context.table[0]
	payload: Dict[str, Any] = {
		"symbol": row["symbol"],
		"side": row["side"],
		"qty": int(row["qty"]),
	}
	context.stock_order_payload = payload
	base = context.stock_client.client.base_url
	context.http_mock.add(
		responses.POST,
		f"{base}/orders",
		json={"order_id": "STK-NEW", "accepted": True},
		status=201,
	)


@when("I place the stock order")
def step_place_stock_order(context):
	context.last_response = context.stock_client.place_order(context.stock_order_payload)


@then("the response status should be {code:d}")
def step_assert_status(context, code: int):
	assert context.last_response.status_code == code, context.last_response.text


@then('the response json should have key "{key}" with value "{value}"')
def step_assert_json_key(context, key: str, value: str):
	assert context.last_response.json is not None
	assert str(context.last_response.json.get(key)) == value