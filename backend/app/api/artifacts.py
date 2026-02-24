from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.rag.answer import generate_ticket_draft
from app.rag.embed import embed_text
from app.rag.retrieve import retrieve_chunks
from app.security import AuthorizationError, ensure_user_project_access
from app.settings import get_settings

router = APIRouter(prefix="/api/artifacts", tags=["artifacts"])


class TicketDraftRequest(BaseModel):
    context_query: str
    user_id: int
    project_id: int


class TicketDraftResponse(BaseModel):
    summary: str
    description: str
    acceptance_criteria: list[str]
    labels: list[str]
    components: list[str]
    risks: list[str]
    dependencies: list[str]
    citations: list[dict[str, str | None]]


DbSession = Annotated[Session, Depends(get_db)]


@router.post("/jira-ticket-draft", response_model=TicketDraftResponse)
def jira_ticket_draft(
    payload: TicketDraftRequest,
    db: DbSession,
) -> TicketDraftResponse:
    try:
        ensure_user_project_access(db, payload.user_id, payload.project_id)
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    settings = get_settings()
    query_vector = embed_text(payload.context_query)
    chunks = retrieve_chunks(
        db=db,
        query_vector=query_vector,
        project_id=payload.project_id,
        top_k=settings.rag_top_k,
    )

    draft: dict[str, Any] = generate_ticket_draft(payload.context_query, chunks)
    draft["citations"] = [
        {
            "source_type": chunk.source_type,
            "title": chunk.title,
            "external_url": chunk.external_url,
            "snippet": chunk.snippet,
        }
        for chunk in chunks
    ]

    return TicketDraftResponse(**draft)
