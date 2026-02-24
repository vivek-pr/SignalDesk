# SignalDesk (MVP)

SignalDesk is a permission-aware, evidence-backed AI Ops Copilot MVP.

## Stack

- Backend: FastAPI (Python 3.12 target)
- DB: Postgres 16 + pgvector
- ORM: SQLAlchemy 2
- Migrations: Alembic
- LLM: OpenAI-compatible API

## Quick start (one command)

```bash
docker compose -f docker/docker-compose.yml up --build
```

API is available at [http://localhost:8000](http://localhost:8000).

## Memory files

Project memory is maintained under:

- `docs/memory/PROJECT_BRIEF.md`
- `docs/memory/DECISIONS.md`
- `docs/memory/WORK_LOG.md`
- `docs/memory/NEXT.md`

## Backend details

See `/Users/vivekpradhan/gitProject/SignalDesk/backend/README.md`.
