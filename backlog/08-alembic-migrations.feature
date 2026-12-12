Feature: Generate and apply versioned database schema migrations
  As a backend developer
  I want Alembic to discover the application's ORM metadata
  So that PostgreSQL schema changes can be reviewed and applied repeatably

  Scenario: Expose all ORM models to Alembic metadata
    Given Alembic loads app.db.session.Base.metadata
    When the model package imports user, project, sprint, work_item, and interaction models
    Then the metadata includes all Phase 1 ORM tables

  Scenario: Configure online migrations using application model metadata
    Given Alembic runs an online migration
    Then env.py configures target_metadata from Base.metadata
    And the migration connection uses a NullPool
    And migration operations run inside a transaction

  Scenario: Generate an initial revision from ORM models
    Given Alembic has been initialized in the backend repository
    When the developer runs "alembic revision --autogenerate -m \"0001_initial_schema\""
    Then Alembic creates a revision reflecting the registered Phase 1 models

  Scenario: Apply the initial schema revision
    Given the configured PostgreSQL database is reachable
    And the initial revision has been generated
    When the developer runs "alembic upgrade head"
    Then the database schema is brought to the latest revision
