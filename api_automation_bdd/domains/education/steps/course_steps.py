from __future__ import annotations

from typing import Any

import responses
from behave import given, when, then


@given('an education course exists with id "{course_id}"')
def step_mock_course(context, course_id: str):
	base = context.education_client.client.base_url
	context.http_mock.add(
		responses.GET,
		f"{base}/courses/{course_id}",
		json={"id": course_id, "title": "Intro to CS", "published": True},
		status=200,
	)


@when('I fetch the education course by id "{course_id}"')
def step_fetch_course(context, course_id: str):
	context.last_response = context.education_client.get_course(course_id)


@given('I will enroll user "{user_id}" to course "{course_id}"')
def step_prepare_enrollment(context, user_id: str, course_id: str):
	context.enroll_user_id = user_id
	context.enroll_course_id = course_id
	base = context.education_client.client.base_url
	context.http_mock.add(
		responses.POST,
		f"{base}/courses/{course_id}/enrollments",
		json={"course_id": course_id, "user_id": user_id, "enrolled": True},
		status=200,
	)


@when("I create an enrollment")
def step_create_enrollment(context):
	context.last_response = context.education_client.enroll(
		context.enroll_course_id, context.enroll_user_id
	)


@then("the response status should be {code:d}")
def step_assert_status(context, code: int):
	assert context.last_response.status_code == code, context.last_response.text


@then('the response json should have key "{key}" with value "{value}"')
def step_assert_json_key(context, key: str, value: str):
	assert context.last_response.json is not None
	assert str(context.last_response.json.get(key)) == value