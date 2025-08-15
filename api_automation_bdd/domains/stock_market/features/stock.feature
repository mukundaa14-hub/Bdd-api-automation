Feature: Stock Market API
  As a trader
  I want to get quotes and place orders
  So that I can trade effectively

  Scenario: Get stock quote
    Given a stock quote exists for symbol "AAPL"
    When I fetch the stock quote for symbol "AAPL"
    Then the response status should be 200
    And the response json should have key "symbol" with value "AAPL"

  Scenario: Place a stock order
    Given I prepare a stock order payload
      | symbol | side | qty |
      | AAPL   | buy  | 10  |
    When I place the stock order
    Then the response status should be 201
    And the response json should have key "accepted" with value "True"