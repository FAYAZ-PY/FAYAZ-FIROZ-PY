Feature: Persist work items and their domain relationships
  As a backend developer
  I want a work-item model with typed attributes and relationships
  So that stories, tasks, bugs, and epics can be represented consistently

  Scenario: Create a work item with required project, workflow, and reporter references
    Given a project, workflow state, and reporter exist
    When a work item is persisted
    Then it receives a UUID primary key
    And project_id, status_id, and reporter_id are required foreign keys
    And ticket_key is required, unique, indexed, and limited to 20 characters
    And title is required and limited to 255 characters
    And created_at and updated_at are timezone-aware timestamps

  Scenario: Apply work-item defaults and optional attributes
    When a work item is created without optional values
    Then item_type defaults to STORY
    And priority defaults to MEDIUM
    And description, story_points, assignee_id, sprint_id, and parent_id may be null
    And status_id remains required

  Scenario: Associate the item with its project, sprint, status, reporter, and assignee
    Given a work item references its related records
    Then its project, status state, and reporter relationships are available
    And its sprint and assignee relationships may be absent
    And assignee_id references users.id with ON DELETE SET NULL
    And sprint_id references sprints.id with ON DELETE SET NULL

  Scenario: Represent parent and child work-item relationships
    Given a work item has a parent or children
    Then parent_id references work_items.id
    And the parent and children relationships can be traversed
    And deleting a parent cascades to its child work items

  Scenario: Support work-item interactions and project deletion
    Given comments and attachments are associated with a work item
    Then the work item exposes its comments and attachments
    And deleting a project cascades to its work items

  Scenario: Optimize sprint-board and status-priority queries
    When the work-item table is created
    Then the idx_workitem_project_sprint index covers project_id and sprint_id
    And the idx_workitem_status_priority index covers status_id and priority
    And project_id, status_id, assignee_id, sprint_id, and parent_id have lookup indexes
