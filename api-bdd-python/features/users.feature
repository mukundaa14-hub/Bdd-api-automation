Feature: Users API
  As a consumer of the Users API
  I want to perform CRUD operations and list users
  So that I can validate core functionality and contracts

  @smoke @users @list
  Scenario: List users on page 2
    When I send a GET request to "/api/users?page=2"
    Then the response status code is 200
    And the response header "Content-Type" contains "application/json"
    And the response json matches schema "users/list_users_response.schema.json"
    And the response json at "$.page" equals 2
    And store "$.data[0].id" as "first_user_id"

  @users @get
  Scenario: Get single user by id
    When I send a GET request to "/api/users/2"
    Then the response status code is 200
    And the response json matches schema "users/single_user_response.schema.json"
    And the response json at "$.data.id" equals 2

  @users @create @update @delete @regression
  Scenario: Create, update, patch and delete a user
    Given I set request body from file "data/users/create_user.json"
    When I send a POST request to "/api/users"
    Then the response status code is 201
    And the response json matches schema "users/create_user_response.schema.json"
    And the response json has path "$.id"
    And store "$.id" as "new_user_id"

    # PUT update
    Given I set request body from file "data/users/update_user.json"
    When I send a PUT request to "/api/users/${new_user_id}"
    Then the response status code is 200
    And the response json matches schema "users/update_user_response.schema.json"

    # PATCH update
    Given I set request body:
      """
      {
        "job": "senior ${new_user_id}"
      }
      """
    When I send a PATCH request to "/api/users/${new_user_id}"
    Then the response status code is 200
    And the response json matches schema "users/patch_user_response.schema.json"

    # DELETE
    When I send a DELETE request to "/api/users/${new_user_id}"
    Then the response status code is 204