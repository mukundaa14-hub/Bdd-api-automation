Feature: Education API
	As an API consumer
	I want to view courses and manage enrollments
	So that I can study effectively

	Background:
		Given I use base URL
		And I set Authorization header

	Scenario: List beginner courses
		When I GET "/education/courses" with query params:
			| level | beginner |
		Then the response code should be 200
		And the response json at "total" should be a number

	Scenario: Enroll fails due to missing prerequisites, then succeeds after completion
		When I POST "/education/enrollments" with json body:
		"""
		{
			"course_id": "adv-ml",
			"student": {"name": "Bob"}
		}
		"""
		Then the response code should be 409
		And the response json at "error" should equal "prerequisites_missing"

		Given I enroll in prerequisite course "intro-ml"
		When I POST "/education/enrollments/{{enrollment_id}}/complete"
		Then the response code should be 200
		And the response json at "status" should equal "completed"

		When I POST "/education/enrollments" with json body:
		"""
		{
			"course_id": "adv-ml",
			"student": {"name": "Bob"}
		}
		"""
		Then the response code should be 200
		And save json path "enrollment_id" as "adv_enr"