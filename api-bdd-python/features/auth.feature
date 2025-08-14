Feature: Auth API
  Validate register and login flows

  @auth @register @positive @smoke @requires_key
  Scenario: Successful registration
    Given I set request body:
      """
      {
        "email": "eve.holt@reqres.in",
        "password": "pistol"
      }
      """
    When I send a POST request to "/api/register"
    Then the response status code is 200
    And the response json matches schema "auth/register_success_response.schema.json"
    And store "$.token" as "register_token"

  @auth @register @negative @requires_key
  Scenario: Registration missing password
    Given I set request body:
      """
      {
        "email": "sydney@fife"
      }
      """
    When I send a POST request to "/api/register"
    Then the response status code is 400
    And the response json matches schema "auth/register_error_response.schema.json"
    And the response json at "$.error" contains "Missing password"

  @auth @login @positive @smoke @requires_key
  Scenario: Successful login
    Given I set request body:
      """
      {
        "email": "eve.holt@reqres.in",
        "password": "cityslicka"
      }
      """
    When I send a POST request to "/api/login"
    Then the response status code is 200
    And the response json matches schema "auth/login_success_response.schema.json"
    And store "$.token" as "login_token"

  @auth @login @negative @requires_key
  Scenario: Login missing password
    Given I set request body:
      """
      {
        "email": "peter@klaven"
      }
      """
    When I send a POST request to "/api/login"
    Then the response status code is 400
    And the response json matches schema "auth/login_error_response.schema.json"
    And the response json at "$.error" contains "Missing password"