Feature: Education advanced cases
  Background:
    Given an education course exists with id "MATH-42"

  Scenario: Course schema validation
    When I fetch the education course by id "MATH-42"
    Then the response status should be 200
    And the education course response should have a valid schema

  Scenario: Enroll invalid user causes failure attachment
    Given I will enroll user "invalid-user" to course "MATH-42"
    When I create an enrollment that fails
    Then the response status should be 200