from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Chunk, Embedding, Source


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: int
    source_type: str
    title: str
    external_url: str | None
    snippet: str
    score: float


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if len(vec_a) != len(vec_b):
        raise ValueError("vectors must have equal length")
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=True))
    norm_a = sqrt(sum(a * a for a in vec_a))
    norm_b = sqrt(sum(b * b for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def retrieve_chunks(
    db: Session,
    query_vector: list[float],
    project_id: int,
    top_k: int,
) -> list[RetrievedChunk]:
    stmt = (
        select(
            Chunk.id,
            Chunk.content,
            Source.source_type,
            Source.title,
            Source.external_url,
            Embedding.vector.cosine_distance(query_vector).label("distance"),
        )
        .join(Embedding, Embedding.chunk_id == Chunk.id)
        .join(Source, Source.id == Chunk.source_id)
        .where(Source.project_id == project_id)
        .order_by(Embedding.vector.cosine_distance(query_vector))
        .limit(top_k)
    )

    rows = db.execute(stmt).all()

    return [
        RetrievedChunk(
            chunk_id=row.id,
            source_type=row.source_type,
            title=row.title,
            external_url=row.external_url,
            snippet=row.content[:500],
            score=max(0.0, 1.0 - float(row.distance)),
        )
        for row in rows
    ]


def rank_chunks_by_similarity(
    query_vector: list[float],
    candidates: list[tuple[int, str, str, str | None, str, list[float]]],
    top_k: int,
) -> list[RetrievedChunk]:
    scored = [
        RetrievedChunk(
            chunk_id=chunk_id,
            source_type=source_type,
            title=title,
            external_url=external_url,
            snippet=snippet[:500],
            score=cosine_similarity(query_vector, embedding),
        )
        for chunk_id, source_type, title, external_url, snippet, embedding in candidates
    ]
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]
