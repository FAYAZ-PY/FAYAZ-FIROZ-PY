Feature: Enforce data integrity and request validation boundaries
  As a backend developer
  I want invalid references and out-of-range values rejected
  So that stored Scrum data remains consistent

  Scenario: Reject project keys outside the supported format
    When a project creation request contains a key that does not match ^[A-Z]{2,10}$
    Then schema validation rejects the request with HTTP 422

  Scenario: Reject story points outside the supported range
    When a work-item create or update request contains story_points below 0 or above 100
    Then schema validation rejects the request with HTTP 422

  Scenario: Generate a unique ticket key for a new work item
    Given a project with a key exists
    When a work item is created
    Then its ticket_key combines the project key and an incrementing integer, such as PROJ-1
    And a duplicate ticket_key is rejected with HTTP 409

  Scenario: Reject a work item that is its own parent
    Given a work item update would set parent_id equal to the work item's id
    When the integrity rule is evaluated
    Then the update is rejected with HTTP 400

  Scenario: Reject a workflow state from another project
    Given a work item belongs to one project
    And the supplied status_id belongs to a different project
    When the integrity rule is evaluated
    Then the update is rejected with HTTP 400

  Scenario: Reject an end date that is not later than the start date
    Given a sprint has both start_date and end_date
    When end_date is earlier than or equal to start_date
    Then the request is rejected with HTTP 400

  Scenario: Enforce password length at the request boundary
    When a user creation request contains a password shorter than 8 or longer than 64 characters
    Then schema validation rejects the request with HTTP 422
