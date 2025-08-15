Feature: Education Courses API
  As a learner
  I want to browse and enroll in courses
  So that I can learn new skills

  Scenario: Get course detail
    Given an education course exists with id "CS-101"
    When I fetch the education course by id "CS-101"
    Then the response status should be 200
    And the response json should have key "title" with value "Intro to CS"

  Scenario: Enroll in a course
    Given I will enroll user "user-1" to course "CS-101"
    When I create an enrollment
    Then the response status should be 200
    And the response json should have key "enrolled" with value "True"