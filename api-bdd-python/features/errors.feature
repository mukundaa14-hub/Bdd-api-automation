Feature: Error scenarios
  Validate error handling and negative flows

  @errors @negative
  Scenario: Get unknown user returns 404
    When I send a GET request to "/api/users/23"
    Then the response status code is 404

  @errors @negative
  Scenario: Get unknown resource returns 404
    When I send a GET request to "/api/unknown/23"
    Then the response status code is 404