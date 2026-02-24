# SignalDesk Project Brief

## What This Project Is
SignalDesk (working name) is an MVP for a permission-aware, evidence-backed AI Ops Copilot. It ingests Slack/Jira operational context, stores chunked content + embeddings, performs retrieval-augmented generation (RAG) with citations, and drafts Jira ticket artifacts.

## Current Status (2026-02-23)
MVP backend is implemented and runnable with Docker Compose.

Implemented:
- FastAPI API service with request-id middleware, structured JSON logs, `/health`, and `/metrics`.
- Postgres 16 + pgvector via Docker Compose.
- Alembic migration for schema + vector extension + ivfflat index.
- Slack export ingestion (folder path or zip path reference).
- Slack export zip upload endpoint (`multipart/form-data`).
- Jira API ingestion using PAT or basic auth.
- Deterministic chunking with overlap and content hashing for idempotency.
- Embeddings generated synchronously at ingest time.
- Retrieval by cosine distance filtered by `project_id`.
- `/api/chat` returns `answer` + `citations[]`.
- `/api/artifacts/jira-ticket-draft` returns structured draft + citations.
- Basic org-aware security check (`user.org_id == project.org_id`).
- Unit tests for chunking, retrieval ranking, citation formatting.
- Unit test for Slack upload endpoint.
- Env-gated integration test scaffold for pgvector retrieval (`TEST_DATABASE_URL`).

## Repo Layout
- `/Users/vivekpradhan/gitProject/SignalDesk/backend`
  - `app/main.py`, `settings.py`, `logging.py`, `db.py`, `models.py`, `security.py`
  - `app/api/{ingest.py,chat.py,artifacts.py}`
  - `app/ingest/{slack_export.py,jira_api.py,chunking.py}`
  - `app/rag/{embed.py,retrieve.py,prompt.py,answer.py}`
  - `app/migrations/...`
  - `app/seed.py`
  - `tests/...`
- `/Users/vivekpradhan/gitProject/SignalDesk/docker/docker-compose.yml`
- `/Users/vivekpradhan/gitProject/SignalDesk/docs/memory/*`

## How To Run
From repo root:

```bash
docker compose -f docker/docker-compose.yml up --build
```

Then seed demo org/user/project:

```bash
docker compose -f docker/docker-compose.yml exec api python -m app.seed
```

Use returned `user_id` and `project_id` for ingest/chat/artifact calls.

## API Endpoints
- `GET /health`
- `GET /metrics`
- `POST /api/ingest/slack_export`
- `POST /api/ingest/slack_export/upload`
- `POST /api/ingest/jira`
- `POST /api/chat`
- `POST /api/artifacts/jira-ticket-draft`

## Security Model (MVP)
Each protected request includes `user_id` + `project_id`. API enforces same-org access by checking `users.org_id == projects.org_id`.

## Known Limitations
- No background workers yet (ingest + embed are synchronous).
- Slack ingest supports export JSON, not OAuth Slack app flow.
- ACL filtering inside retrieved chunk set is placeholder for future fine-grained auth.
- Python runtime target is 3.12 in project metadata; local validation here used 3.11 due host constraints.
