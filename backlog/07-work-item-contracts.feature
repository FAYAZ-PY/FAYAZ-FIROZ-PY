Feature: Validate work-item and detail-view API contracts
  As an API consumer
  I want work-item payloads and responses to use consistent typed fields
  So that item creation, partial updates, and detail rendering are predictable

  Scenario: Validate work-item creation input
    When a work-item creation payload is validated
    Then project_id and status_id are required UUIDs
    And title must contain between 3 and 255 characters
    And description may be null
    And item_type defaults to STORY
    And priority defaults to MEDIUM
    And story_points may be null or an integer from 0 through 100
    And assignee_id, sprint_id, and parent_id may be null

  Scenario: Validate a partial work-item update
    When a work-item update payload is validated
    Then every declared work-item attribute may be omitted
    And a provided title must contain between 3 and 255 characters
    And a provided story_points value must be an integer from 0 through 100
    And provided item_type and priority values must use their respective enums

  Scenario: Serialize a work-item response from ORM attributes
    Given a persisted work item is serialized as WorkItemResponse
    Then the response includes its identifiers, ticket key, title, type, priority, story points, status, assignee, reporter, sprint, parent, and timestamps
    And the response can be populated from ORM attributes

  Scenario: Serialize comments and attachments for a work-item detail view
    Given a persisted work item has comments and attachments
    When it is serialized as WorkItemDetailResponse
    Then the response includes the base work-item response fields
    And assignee may be null
    And reporter is serialized as UserResponse
    And each comment includes id, body, author, and created_at
    And each attachment includes id, file_name, s3_url, file_size_bytes, mime_type, and uploaded_at
    And comments and attachments default to empty lists
