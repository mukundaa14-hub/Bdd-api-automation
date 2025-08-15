from __future__ import annotations

from typing import Any, Dict

from framework.http_client import HttpClient, HttpResponse


class DeliveryClient:
	def __init__(self, base_url: str, timeout_seconds: float) -> None:
		self.client = HttpClient(base_url, timeout_seconds=timeout_seconds)

	def get_order(self, order_id: str) -> HttpResponse:
		return self.client.get(f"/orders/{order_id}")

	def create_order(self, payload: Dict[str, Any]) -> HttpResponse:
		return self.client.post("/orders", json=payload)