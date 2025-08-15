from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


@dataclass
class HttpResponse:
	status_code: int
	json: Optional[Dict[str, Any]]
	text: str
	headers: Dict[str, str]
	request_method: str
	request_url: str
	request_headers: Dict[str, str]
	request_body_text: Optional[str]


class HttpClient:
	def __init__(self, base_url: str, timeout_seconds: float = 10.0, max_retries: int = 2):
		self.base_url = base_url.rstrip("/")
		self.timeout_seconds = timeout_seconds

		session = requests.Session()
		retry = Retry(
			total=max_retries,
			read=max_retries,
			connect=max_retries,
			backoff_factor=0.25,
			status_forcelist=(429, 500, 502, 503, 504),
			allowed_methods=("GET", "POST", "PUT", "PATCH", "DELETE"),
		)
		adapter = HTTPAdapter(max_retries=retry)
		session.mount("http://", adapter)
		session.mount("https://", adapter)
		self.session = session

	def _full_url(self, path: str) -> str:
		path = path if path.startswith("/") else f"/{path}"
		return f"{self.base_url}{path}"

	def request(self, method: str, path: str, *, headers: Optional[Dict[str, str]] = None, params: Optional[Dict[str, Any]] = None, json: Optional[Dict[str, Any]] = None) -> HttpResponse:
		response = self.session.request(
			method=method.upper(),
			url=self._full_url(path),
			headers=headers,
			params=params,
			json=json,
			timeout=self.timeout_seconds,
		)
		try:
			payload = response.json() if response.headers.get("content-type", "").startswith("application/json") else None
		except Exception:
			payload = None
		prep = response.request
		request_headers = dict(prep.headers) if prep is not None else {}
		request_method = prep.method if prep is not None else method.upper()
		request_url = prep.url if prep is not None else self._full_url(path)
		# Best-effort request body capture
		request_body_text = None
		if json is not None:
			try:
				import json as _json
				request_body_text = _json.dumps(json)
			except Exception:
				request_body_text = str(json)
		elif prep is not None and getattr(prep, 'body', None):
			try:
				request_body_text = prep.body.decode() if isinstance(prep.body, (bytes, bytearray)) else str(prep.body)
			except Exception:
				request_body_text = str(prep.body)
		return HttpResponse(
			status_code=response.status_code,
			json=payload,
			text=response.text,
			headers=dict(response.headers),
			request_method=request_method,
			request_url=request_url,
			request_headers=request_headers,
			request_body_text=request_body_text,
		)

	def get(self, path: str, **kwargs: Any) -> HttpResponse:
		return self.request("GET", path, **kwargs)

	def post(self, path: str, **kwargs: Any) -> HttpResponse:
		return self.request("POST", path, **kwargs)

	def put(self, path: str, **kwargs: Any) -> HttpResponse:
		return self.request("PUT", path, **kwargs)

	def patch(self, path: str, **kwargs: Any) -> HttpResponse:
		return self.request("PATCH", path, **kwargs)

	def delete(self, path: str, **kwargs: Any) -> HttpResponse:
		return self.request("DELETE", path, **kwargs)