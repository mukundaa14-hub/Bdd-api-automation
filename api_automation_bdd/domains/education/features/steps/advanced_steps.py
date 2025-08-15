from __future__ import annotations

from typing import Any, Dict

import responses
from behave import when, then, given

from framework.schema_validator import validate_json_schema


@then("the education course response should have a valid schema")
def step_validate_course_schema(context):
	assert context.last_response.json is not None
	schema: Dict[str, Any] = {
		"type": "object",
		"required": ["id", "title", "published"],
		"properties": {
			"id": {"type": "string"},
			"title": {"type": "string"},
			"published": {"type": "boolean"},
		},
	}
	validate_json_schema(context.last_response.json, schema)


@when("I create an enrollment that fails")
def step_enroll_fails(context):
	base = context.education_client.client.base_url
	context.http_mock.add(
		responses.POST,
		f"{base}/courses/{context.enroll_course_id}/enrollments",
		json={"error": "bad_request", "message": "Invalid user"},
		status=400,
	)
	context.last_response = context.education_client.enroll(
		context.enroll_course_id, context.enroll_user_id
	)