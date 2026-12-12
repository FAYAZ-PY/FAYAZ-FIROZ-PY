Feature: Verify Phase 1 data-layer deliverables
  As a development team
  We want focused checks for the schemas and contracts
  So that later service and API work can depend on a verified data foundation

  Scenario: Install the documented Phase 1 backend dependencies
    Given the backend dependency manifest is prepared
    When the Phase 1 dependency set is installed
    Then FastAPI, Uvicorn, SQLAlchemy, Pydantic, Alembic, and psycopg2-binary are available

  Scenario: Configure the database URL for local and deployed environments
    Given the application runs locally or on AWS EC2
    Then DATABASE_URL can be supplied through the process environment
    And the local fallback behavior is covered by a test

  Scenario: Verify ORM creation and uniqueness constraints
    Given the ORM models are registered in Base.metadata
    When focused model tests create the schema and attempt duplicate unique values
    Then model creation succeeds for valid records
    And duplicate user email, project key, or ticket key values are rejected

  Scenario: Verify Pydantic validation boundaries
    Given the Phase 1 request schemas are available
    When focused tests exercise valid and invalid boundary values
    Then the documented field constraints and enum values are accepted or rejected as specified

  Scenario: Verify Alembic can create the Phase 1 schema
    Given the initial migration has been generated
    When the migration is applied to a test PostgreSQL database
    Then all registered Phase 1 tables, foreign keys, and indexes are present
