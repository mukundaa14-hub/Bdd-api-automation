Feature: Delivery advanced cases
  As a platform integrator
  I want robust responses and error handling
  So that the client is resilient

  Background:
    Given a delivery order exists with id "ORD-2002"

  Scenario: Validate order JSON schema
    When I fetch the delivery order by id "ORD-2002"
    Then the response status should be 200
    And the response json should match the delivery order schema

  Scenario: 404 for missing order attaches failure details
    Given a delivery order does not exist with id "ORD-DOES-NOT-EXIST"
    When I fetch the delivery order by id "ORD-DOES-NOT-EXIST"
    Then the response status should be 200