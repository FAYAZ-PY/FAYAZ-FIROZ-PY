Feature: Persist project sprints and workflow states
  As a backend developer
  I want sprint and board workflow models
  So that each project can define its iterations and board columns

  Scenario: Create a planned sprint for a project
    Given a project exists
    When a sprint is created for that project
    Then the sprint receives a UUID primary key
    And project_id is required, indexed, and references the project
    And status defaults to PLANNED
    And name is required and limited to 100 characters
    And goal, start_date, and end_date may be null
    And created_at is a timezone-aware timestamp

  Scenario: Find project sprints by lifecycle status
    Given sprint rows exist for a project
    When the database queries sprints by project_id and status
    Then the composite index idx_sprint_project_status is available
    And deleting a project cascades to its sprints

  Scenario: Create an ordered workflow state for a project
    Given a project exists
    When a workflow state is created for that project
    Then the state receives a UUID primary key
    And project_id is required, indexed, and references the project
    And name is limited to 50 characters
    And category defaults to TO_DO
    And position defaults to 0
    And deleting a project cascades to its workflow states

  Scenario: Relate workflow states to work items
    Given workflow states and work items exist
    Then a workflow state can expose its associated work items
    And each work item can reference its status state
