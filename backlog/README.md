# Phase 1 implementation backlog

This backlog translates [the Phase 1 LLD](../docs/LLD_phase1_md) into small, ordered engineering increments. Each `.feature` file uses Gherkin and contains a user-story statement plus acceptance scenarios.

## Suggested delivery order

1. `01-database-session.feature` — database configuration, SQLAlchemy base, and request-scoped sessions.
2. `02-core-enums-and-identity.feature` — domain enums, users, projects, and project membership.
3. `03-sprints-and-workflows.feature` — sprint and workflow-state persistence.
4. `04-work-items.feature` — work-item persistence and relationships.
5. `05-comments-and-attachments.feature` — work-item interaction persistence.
6. `06-auth-project-sprint-contracts.feature` — authentication, user, project, and sprint schemas.
7. `07-work-item-contracts.feature` — work-item and nested interaction schemas.
8. `08-alembic-migrations.feature` — model discovery and schema migration lifecycle.
9. `09-data-integrity.feature` — validation and integrity rules.
10. `10-phase-one-verification.feature` — completion checks and focused tests.

Stories are scoped to Phase 1 data foundations; service behavior, HTTP routes, authentication flows, board synchronization, and deployment work belong to later phases unless explicitly stated in a scenario.

## Source notes and open decisions

- The Phase 1 LLD is the source of acceptance criteria. The HLD describes the broader system, but its simplified table summary differs from the detailed Phase 1 model list; this backlog follows the detailed LLD model definitions.
- The LLD mentions organizational hierarchy but does not define an Organization model or its fields/relations. No Organization model story is assumed here.
- The LLD requires ticket keys to be generated from a project key and incrementing number, but does not specify the concurrency-safe sequence mechanism or how counters are stored. Confirm the mechanism before implementation.
- The LLD requires integrity enforcement for same-project workflow states, self-parenting, and sprint date order, but does not fully specify which rules must be database constraints versus application/schema validation. Confirm the enforcement boundary while implementing.
- Authorization rules for project membership roles, exact database check-constraint definitions, and migration downgrade policy are not specified by the LLD and are intentionally not invented.
