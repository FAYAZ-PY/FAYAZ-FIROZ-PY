Feature: Persist domain enums, users, projects, and project memberships
  As a backend developer
  I want typed identity and project models
  So that membership and role data can be stored with relational integrity

  Scenario: Restrict domain values to the supported enum members
    When the domain enums are imported
    Then UserRole supports ADMIN, PRODUCT_OWNER, SCRUM_MASTER, and DEVELOPER
    And WorkItemType supports EPIC, STORY, TASK, and BUG
    And WorkItemPriority supports LOW, MEDIUM, HIGH, and URGENT
    And SprintStatus supports PLANNED, ACTIVE, and COMPLETED
    And StateCategory supports TO_DO, IN_PROGRESS, and DONE
    And each enum value is represented by its string value in Python

  Scenario: Create a user with database-generated identity and timestamps
    Given a user is persisted without an explicit UUID or timestamps
    When the user row is created
    Then it receives a UUID primary key
    And created_at and updated_at are timezone-aware timestamps
    And is_active defaults to true
    And role defaults to DEVELOPER

  Scenario: Enforce required and unique user identity fields
    Given a user is persisted
    Then email is required, limited to 255 characters, and unique with an index
    And password_hash is required and limited to 255 characters
    And full_name is required and limited to 100 characters
    And role and is_active are required

  Scenario: Track user updates and project memberships
    Given a persisted user is updated
    Then updated_at is refreshed
    And the user can have project memberships and assigned work items
    And deleting a user cascades to its project-membership rows

  Scenario: Persist a project and its project key
    Given a project is created with a name and key
    When the project row is persisted
    Then it receives a UUID primary key and a timezone-aware created_at timestamp
    And name is required and limited to 100 characters
    And key is required, unique, indexed, and limited to 10 characters
    And description may be null

  Scenario: Represent project membership with a composite key and role overlay
    Given a user is added to a project
    When the membership row is persisted
    Then project_id and user_id form its composite primary key
    And both identifiers reference their respective parent rows
    And member_role defaults to DEVELOPER
    And joined_at is set to a timezone-aware timestamp
    And deleting the project or user cascades to the membership row
