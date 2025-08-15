Feature: Stock advanced cases
  Background:
    Given a stock quote exists for symbol "MSFT"

  Scenario: Quote schema validation
    When I fetch the stock quote for symbol "MSFT"
    Then the response status should be 200
    And the stock quote response should have a valid schema

  Scenario: Place order rejected attaches failure
    Given I prepare a stock order payload
      | symbol | side | qty |
      | MSFT   | sell | 0   |
    When I place the stock order and it is rejected
    Then the response status should be 201