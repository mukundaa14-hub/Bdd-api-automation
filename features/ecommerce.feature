Feature: E-commerce API
	As an API consumer
	I want to browse products, create carts, and checkout with idempotency
	So that I can reliably place orders

	Background:
		Given I use base URL
		And I set Authorization header

	Scenario: List products with pagination and sorting
		When I GET "/ecommerce/products" with query params:
			| page_size | 5    |
			| sort      | price|
			| order     | desc |
		Then the response code should be 200
		And the response should have json at "items" with length 5
		And the response json at "page" should be 1
		And the response json at "page_size" should be 5

	Scenario: Create cart and checkout with idempotency
		When I POST "/ecommerce/cart" with json body:
		"""
		{
			"items": [
				{"sku": "SKU-001", "qty": 2},
				{"sku": "SKU-010", "qty": 1}
			]
		}
		"""
		Then the response code should be 200
		And save json path "cart_id" as "cart_id"

		When I POST "/ecommerce/checkout" with headers:
			| Idempotency-Key | idem-123 |
		And with json body:
		"""
		{
			"cart_id": "{{cart_id}}",
			"payment_method": "card"
		}
		"""
		Then the response code should be 200
		And save json path "order_id" as "order_id"

		When I POST "/ecommerce/checkout" with headers:
			| Idempotency-Key | idem-123 |
		And with json body:
		"""
		{
			"cart_id": "{{cart_id}}",
			"payment_method": "card"
		}
		"""
		Then the response code should be 200
		And the response json at "order_id" should equal "{{order_id}}"
		And the response json at "status" should equal "confirmed"

	Scenario: Invalid sort parameter returns 400
		When I GET "/ecommerce/products" with query params:
			| sort | foo |
		Then the response code should be 400
		And the response json at "error" should equal "invalid_sort"