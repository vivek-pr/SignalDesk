# Work Log

## 2026-02-22
- Scaffolded full repository structure for backend, Docker, migrations, tests, and memory docs.
  - Why: Establish consistent baseline for iterative agent development.
- Implemented FastAPI app with request-id middleware, structured logging, health, and metrics endpoints.
  - Why: Provide minimal observability and traceability for every request.
- Added settings management via `pydantic-settings` and centralized DB session wiring.
  - Why: Keep configuration and secrets environment-driven.
- Implemented SQLAlchemy models and Alembic migration for organizations/users/projects/sources/chunks/embeddings.
  - Why: Meet required schema and ensure reproducible local DB setup.
- Enabled pgvector extension and ivfflat cosine index in migration.
  - Why: Support vector similarity retrieval in Postgres.
- Built Slack export ingestion (`folder_path` or `zip_path`) with parsing, chunking, and embedding persistence.
  - Why: Deliver required Slack MVP ingest path.
- Built Jira ingestion via REST API using PAT or basic auth + JQL.
  - Why: Deliver required Jira MVP ingest path.
- Implemented deterministic chunking with overlap and SHA-256 content hashes.
  - Why: Ensure consistent chunk boundaries and ingestion idempotency.
- Implemented retrieval pipeline and RAG answer/ticket draft generation with citations.
  - Why: Deliver `/api/chat` and `/api/artifacts/jira-ticket-draft` core functionality.
- Added org-level authorization check for ingest/chat/artifact endpoints.
  - Why: Enforce MVP permission-awareness requirement.
- Added seed script to create demo org/user/project records.
  - Why: Make first-run API testing easier.
- Added unit tests for chunking, retrieval scoring, and citation formatting.
  - Why: Validate critical deterministic behavior and output contract.
- Ran checks:
  - `ruff check app tests` passed.
  - `PYTHONPATH=. pytest` passed (5 tests).
  - Why: Verify quality bar in current local environment.

## 2026-02-23
- Added `POST /api/ingest/slack_export/upload` to ingest Slack export zip files via multipart upload.
  - Why: Remove dependency on pre-mounted local paths for common ingest workflows.
- Added test coverage for Slack upload endpoint behavior with dependency and service monkeypatching.
  - Why: Ensure endpoint contract remains stable without requiring DB/network in unit tests.
- Added env-gated integration test scaffold for pgvector retrieval (`tests/integration/test_pgvector_retrieval.py`).
  - Why: Validate retrieval ordering against real Postgres+pgvector when test DB is available.
- Updated backend README with new upload API usage and optional integration test command.
  - Why: Keep runbook aligned with current API surface and validation flow.
- Ran checks:
  - `ruff check app tests` passed.
  - `PYTHONPATH=. pytest` passed (`6 passed, 1 skipped` where skipped integration needs `TEST_DATABASE_URL`).
  - Why: Verify no regressions from continuation changes.
