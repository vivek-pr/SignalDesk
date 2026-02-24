# Decisions

## 2026-02-22: Use Postgres + pgvector for MVP vector store
- Context: Need a simple local-first stack with relational + vector support.
- Decision: Keep vectors in Postgres (`pgvector`) instead of introducing a separate vector DB.
- Consequences: Fewer moving parts for MVP; can evolve later if scale/search behavior requires dedicated vector infra.

## 2026-02-22: Ingest Slack export JSON first, Slack API later
- Context: MVP needs reliable Slack ingestion with low setup friction.
- Decision: Implement Slack export folder/zip ingestion first.
- Consequences: Fast path to usable ingestion; no Slack OAuth/app bot setup needed in MVP.

## 2026-02-22: Synchronous embedding at ingestion time
- Context: MVP prioritizes simplicity and end-to-end functionality.
- Decision: Embed chunks inline during ingestion request handling.
- Consequences: Easier implementation; slower ingest calls and no retry queue yet.

## 2026-02-22: Simple org-level auth check for protected endpoints
- Context: MVP requires permission awareness without full ACL graph.
- Decision: Require `user_id` + `project_id` and enforce `user.org_id == project.org_id`.
- Consequences: Coarse-grained auth now; fine-grained source/chunk ACL filtering deferred.

## 2026-02-22: Use content-hash idempotency for chunks
- Context: Re-ingestion should avoid duplicate chunks/embeddings.
- Decision: Store SHA-256 `content_hash` and skip existing hashes.
- Consequences: Prevents duplicates for identical chunk text, including cross-source duplicates.

## 2026-02-23: Add Slack zip upload API alongside path-based ingestion
- Context: Path-based ingestion requires mounted filesystem paths and is cumbersome for manual testing.
- Decision: Add `POST /api/ingest/slack_export/upload` accepting multipart zip upload.
- Consequences: Easier local/operator workflow; preserves existing path-based endpoint for automation.

## 2026-02-23: Add env-gated pgvector integration test scaffold
- Context: Unit tests validate logic but not real pgvector SQL behavior.
- Decision: Add integration test marked `integration`, executed only when `TEST_DATABASE_URL` is set.
- Consequences: Better confidence in retrieval correctness against Postgres+pgvector without forcing DB dependency in default CI/local runs.
