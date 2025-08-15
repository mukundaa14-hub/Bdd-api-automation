from __future__ import annotations

from typing import Any, Dict

from framework.http_client import HttpClient, HttpResponse


class EducationClient:
	def __init__(self, base_url: str, timeout_seconds: float) -> None:
		self.client = HttpClient(base_url, timeout_seconds=timeout_seconds)

	def get_course(self, course_id: str) -> HttpResponse:
		return self.client.get(f"/courses/{course_id}")

	def enroll(self, course_id: str, user_id: str) -> HttpResponse:
		return self.client.post(f"/courses/{course_id}/enrollments", json={"user_id": user_id})