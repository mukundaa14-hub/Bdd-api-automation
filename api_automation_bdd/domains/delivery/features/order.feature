Feature: Delivery Orders API
  As a consumer of the delivery service
  I want to retrieve and create orders
  So that I can manage deliveries

  Scenario: Get an existing order by id
    Given a delivery order exists with id "ORD-1001"
    When I fetch the delivery order by id "ORD-1001"
    Then the response status should be 200
    And the response json should have key "id" with value "ORD-1001"

  Scenario: Create a new delivery order
    Given I prepare a delivery order payload
      | item       | quantity |
      | Pizza      | 2        |
      | Soda       | 3        |
    When I create the delivery order
    Then the response status should be 201
    And the response json should have key "status" with value "created"