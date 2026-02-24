# SignalDesk Backend

FastAPI backend for SignalDesk MVP. It ingests Slack export + Jira issues, chunks and embeds data into Postgres/pgvector, retrieves evidence with citations, and generates ticket drafts.

## Run

From repository root:

```bash
docker compose -f docker/docker-compose.yml up --build
```

This starts Postgres + API and runs migrations on API startup.

## Environment variables

`docker/docker-compose.yml` passes through these variables:

- `OPENAI_API_KEY` (required for chat/embeddings)
- `OPENAI_BASE_URL` (optional)
- `OPENAI_CHAT_MODEL` (default `gpt-4o-mini`)
- `OPENAI_EMBED_MODEL` (default `text-embedding-3-large`)
- `JIRA_BASE_URL`
- `JIRA_EMAIL`
- `JIRA_API_TOKEN`
- `JIRA_PAT` (optional alternative)
- `JIRA_JQL` (default `project = XYZ ORDER BY updated DESC`)

## Seed demo org/user/project

After services are up:

```bash
docker compose -f docker/docker-compose.yml exec api python -m app.seed
```

Use the printed `user_id` and `project_id` for API calls.

## Endpoints

- `GET /health`
- `GET /metrics`
- `POST /api/ingest/slack_export`
- `POST /api/ingest/slack_export/upload`
- `POST /api/ingest/jira`
- `POST /api/chat`
- `POST /api/artifacts/jira-ticket-draft`

## Request examples

Slack export ingest (folder path mounted into API container):

```bash
curl -X POST http://localhost:8000/api/ingest/slack_export \
  -H 'content-type: application/json' \
  -d '{
    "project_id": 1,
    "user_id": 1,
    "folder_path": "/data/slack-export"
  }'
```

Slack export ingest (zip path):

```bash
curl -X POST http://localhost:8000/api/ingest/slack_export \
  -H 'content-type: application/json' \
  -d '{
    "project_id": 1,
    "user_id": 1,
    "zip_path": "/data/slack-export.zip"
  }'
```

Slack export ingest (upload zip):

```bash
curl -X POST http://localhost:8000/api/ingest/slack_export/upload \
  -F project_id=1 \
  -F user_id=1 \
  -F file=@/absolute/path/to/slack-export.zip
```

Jira ingest:

```bash
curl -X POST http://localhost:8000/api/ingest/jira \
  -H 'content-type: application/json' \
  -d '{"project_id": 1, "user_id": 1}'
```

RAG chat:

```bash
curl -X POST http://localhost:8000/api/chat \
  -H 'content-type: application/json' \
  -d '{"query": "What changed in incident handling?", "user_id": 1, "project_id": 1}'
```

Ticket draft:

```bash
curl -X POST http://localhost:8000/api/artifacts/jira-ticket-draft \
  -H 'content-type: application/json' \
  -d '{"context_query": "API timeout spikes during deploys", "user_id": 1, "project_id": 1}'
```

## Tests and lint

Local (non-container) quick checks:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi openai pgvector 'psycopg[binary]' pydantic-settings requests sqlalchemy pytest ruff
PYTHONPATH=. pytest
ruff check app tests
```

Integration retrieval test (optional, requires pgvector DB):

```bash
export TEST_DATABASE_URL='postgresql+psycopg://signaldesk:signaldesk@localhost:5432/signaldesk'
pytest -m integration
```

## Architecture summary

- Ingestion services parse source payloads and persist `sources`, `chunks`, `embeddings`.
- Embeddings are generated synchronously at ingest time.
- Retrieval uses pgvector cosine distance, filtered by `project_id`.
- Responses include evidence citations (`source_type`, `title`, `external_url`, `snippet`).
- Security check enforces `user.org_id == project.org_id` before ingest/chat/artifact calls.
