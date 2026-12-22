Feature: Configure database connectivity and request-scoped sessions
  As a backend developer
  I want a shared SQLAlchemy database foundation
  So that API handlers can safely use PostgreSQL with predictable connection usage

  Scenario: Read the database URL from the runtime environment
    Given the backend process has a DATABASE_URL environment variable
    When the SQLAlchemy engine is initialized
    Then the engine uses that DATABASE_URL
    And SQLAlchemy echo logging is disabled

  Scenario: Use the documented local database URL when none is configured
    Given the backend process has no DATABASE_URL environment variable
    When the SQLAlchemy engine is initialized
    Then the engine uses "postgresql://postgres:postgres@localhost:5432/scrum_db"

  Scenario: Apply the connection pool limits for the single-instance deployment
    When the SQLAlchemy engine is initialized
    Then its pool size is 10
    And its maximum overflow is 20
    And its connection recycle interval is 1800 seconds
    And connection pre-ping is enabled

  Scenario: Provide and close a database session for a request
    Given a FastAPI handler requests a database session
    When the get_db dependency is iterated
    Then it yields a session from SessionLocal
    And it closes that session after the request completes, including when the handler raises an error

  Scenario: Share the declarative base with ORM models
    Given an ORM model inherits from the application declarative base
    When the model is imported
    Then its table metadata is registered on Base.metadata
