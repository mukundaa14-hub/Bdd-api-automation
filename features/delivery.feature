Feature: Delivery API
	As an API consumer
	I want to get shipping quotes and track shipments
	So that I can deliver packages

	Background:
		Given I use base URL
		And I set Authorization header

	Scenario: Get a shipping quote and create a shipment
		When I POST "/delivery/quotes" with json body:
		"""
		{
			"weight_kg": 1.5,
			"distance_km": 120,
			"sla": "express"
		}
		"""
		Then the response code should be 200
		And save json path "quote_id" as "quote_id"
		And the response json at "price" should be a number

		When I POST "/delivery/shipments" with json body:
		"""
		{
			"quote_id": "{{quote_id}}",
			"address": {"line1": "221B Baker Street", "zip": "NW16XE"}
		}
		"""
		Then the response code should be 200
		And save json path "shipment_id" as "shipment_id"
		And save json path "tracking_number" as "tracking"

	Scenario: Tracking progresses to delivered
		Given I have created a delivery shipment
		When I GET "/delivery/shipments/{{shipment_id}}/tracking"
		Then the response code should be 200
		And the response json at "status" should not equal "label_created"
		When I GET "/delivery/shipments/{{shipment_id}}/tracking"
		Then the response code should be 200
		When I GET "/delivery/shipments/{{shipment_id}}/tracking"
		Then the response code should be 200
		And the response json at "status" should equal "delivered"

	Scenario: Rate limiting on quotes
		When I POST "/delivery/quotes" with json body:
		"""
		{"weight_kg": 1, "distance_km": 10}
		"""
		Then the response code should be 200
		When I POST "/delivery/quotes" with json body:
		"""
		{"weight_kg": 1, "distance_km": 10}
		"""
		Then the response code should be 200
		When I POST "/delivery/quotes" with json body:
		"""
		{"weight_kg": 1, "distance_km": 10}
		"""
		Then the response code should be 200
		When I POST "/delivery/quotes" with json body:
		"""
		{"weight_kg": 1, "distance_km": 10}
		"""
		Then the response code should be 200
		When I POST "/delivery/quotes" with json body:
		"""
		{"weight_kg": 1, "distance_km": 10}
		"""
		Then the response code should be 200
		When I POST "/delivery/quotes" with json body:
		"""
		{"weight_kg": 1, "distance_km": 10}
		"""
		Then the response code should be 429