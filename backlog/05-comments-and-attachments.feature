Feature: Persist comments and attachment metadata
  As a backend developer
  I want work-item interaction metadata stored with its owner and author
  So that detail views can retrieve comments and attachment records

  Scenario: Persist a comment on a work item
    Given a work item and author exist
    When a comment is persisted
    Then it receives a UUID primary key
    And work_item_id and author_id are required foreign keys
    And body is required
    And created_at is a timezone-aware timestamp
    And deleting the work item cascades to its comments

  Scenario: Retrieve comments efficiently for a work item
    Given comments exist for a work item
    When comment history is queried by work_item_id
    Then the work_item_id lookup index is available

  Scenario: Persist attachment metadata for a work item
    Given a work item and uploader exist
    When attachment metadata is persisted
    Then it receives a UUID primary key
    And work_item_id and uploaded_by_id are required foreign keys
    And file_name, s3_url, file_size_bytes, and mime_type are required
    And file_name is limited to 255 characters
    And s3_url is limited to 512 characters
    And file_size_bytes uses a large-integer database type
    And mime_type is limited to 100 characters
    And uploaded_at is a timezone-aware timestamp
    And deleting the work item cascades to its attachment metadata
