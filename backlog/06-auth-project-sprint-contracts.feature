Feature: Validate authentication, user, project, and sprint API contracts
  As an API consumer
  I want request and response data to follow typed contracts
  So that invalid payloads are rejected and persisted records serialize consistently

  Scenario: Validate user creation input
    When a user creation payload is validated
    Then email must be a valid email address
    And full_name must contain between 2 and 100 characters
    And password must contain between 8 and 64 characters
    And role defaults to DEVELOPER and accepts only a UserRole value

  Scenario: Serialize a user response without exposing password data
    Given a persisted user is serialized as UserResponse
    Then the response includes id, email, full_name, role, is_active, and created_at
    And the response can be populated from ORM attributes
    And password and password_hash are not response fields

  Scenario: Validate user login input and token response shape
    When a login payload is validated
    Then email must be a valid email address
    And password is required
    When a token response is serialized
    Then it includes access_token, token_type, and user
    And token_type defaults to "bearer"

  Scenario: Validate project creation input
    When a project creation payload is validated
    Then name must contain between 2 and 100 characters
    And key must contain between 2 and 10 uppercase letters
    And description may be null

  Scenario: Serialize a project response from ORM attributes
    Given a persisted project is serialized as ProjectResponse
    Then the response includes id, name, key, description, and created_at
    And the response can be populated from ORM attributes

  Scenario: Validate sprint creation and update input
    When a sprint creation payload is validated
    Then project_id and a name between 2 and 100 characters are required
    And goal, start_date, and end_date may be null
    When a sprint update payload is validated
    Then name, goal, start_date, end_date, and status may each be omitted
    And a provided status must be a SprintStatus value

  Scenario: Serialize a sprint response from ORM attributes
    Given a persisted sprint is serialized as SprintResponse
    Then the response includes id, project_id, name, goal, start_date, end_date, status, and created_at
    And the response can be populated from ORM attributes
