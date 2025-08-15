from __future__ import annotations

from typing import Any, Dict

from framework.http_client import HttpClient, HttpResponse


class StockClient:
	def __init__(self, base_url: str, timeout_seconds: float) -> None:
		self.client = HttpClient(base_url, timeout_seconds=timeout_seconds)

	def get_quote(self, symbol: str) -> HttpResponse:
		return self.client.get(f"/quotes/{symbol}")

	def place_order(self, payload: Dict[str, Any]) -> HttpResponse:
		return self.client.post("/orders", json=payload)