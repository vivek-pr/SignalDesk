from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.rag.answer import format_citations, generate_answer
from app.rag.embed import embed_text
from app.rag.retrieve import retrieve_chunks
from app.security import AuthorizationError, ensure_user_project_access
from app.settings import get_settings

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    query: str
    user_id: int
    project_id: int


class Citation(BaseModel):
    source_type: str
    title: str
    external_url: str | None
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]


DbSession = Annotated[Session, Depends(get_db)]


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, db: DbSession) -> ChatResponse:
    try:
        ensure_user_project_access(db, payload.user_id, payload.project_id)
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    query_vector = embed_text(payload.query)
    settings = get_settings()
    retrieved = retrieve_chunks(
        db=db,
        query_vector=query_vector,
        project_id=payload.project_id,
        top_k=settings.rag_top_k,
    )
    answer = generate_answer(payload.query, retrieved)
    citations = [Citation(**item) for item in format_citations(retrieved)]
    return ChatResponse(answer=answer, citations=citations)
