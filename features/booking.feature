Feature: Booking API
	As an API consumer
	I want to search offers and manage reservations
	So that I can plan trips

	Background:
		Given I use base URL
		And I set Authorization header

	Scenario: Search offers within valid dates
		When I POST "/booking/search" with json body:
		"""
		{
			"origin": "NYC",
			"destination": "SFO",
			"start_date": "2030-01-10T00:00:00Z",
			"end_date": "2030-01-15T00:00:00Z"
		}
		"""
		Then the response code should be 200
		And the response json at "total" should be a number

	Scenario: Create reservation idempotently and cancel with refund
		Given I search any valid booking offer and save one as "offer_id"
		When I POST "/booking/reservations" with headers:
			| Idempotency-Key | res-111 |
		And with json body:
		"""
		{
			"offer_id": "{{offer_id}}",
			"traveler": {"name": "Alice"}
		}
		"""
		Then the response code should be 200
		And save json path "reservation_id" as "reservation_id"

		When I POST "/booking/reservations" with headers:
			| Idempotency-Key | res-111 |
		And with json body:
		"""
		{
			"offer_id": "{{offer_id}}",
			"traveler": {"name": "Alice"}
		}
		"""
		Then the response code should be 200
		And the response json at "reservation_id" should equal "{{reservation_id}}"

		When I POST "/booking/reservations/{{reservation_id}}/cancel"
		Then the response code should be 200
		And the response json at "status" should equal "canceled"