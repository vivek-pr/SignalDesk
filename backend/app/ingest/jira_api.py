from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import requests
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ingest.chunking import chunk_text
from app.models import Chunk, Embedding, Source
from app.rag.embed import embed_texts
from app.settings import get_settings


@dataclass(frozen=True)
class JiraIssue:
    key: str
    summary: str
    description: str
    comments: list[str]
    created_at: datetime
    raw: dict[str, Any]


def _parse_jira_dt(value: str | None) -> datetime:
    if not value:
        return datetime.now(UTC)
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%f%z").astimezone(UTC)
    except ValueError:
        return datetime.now(UTC)


def _adf_to_text(node: Any) -> str:
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        text = ""
        if "text" in node and isinstance(node["text"], str):
            text += node["text"]
        content = node.get("content", [])
        if isinstance(content, list):
            text += " ".join(_adf_to_text(child) for child in content)
        return text.strip()
    if isinstance(node, list):
        return " ".join(_adf_to_text(child) for child in node)
    return ""


def _jira_auth_headers() -> tuple[dict[str, str], tuple[str, str] | None]:
    settings = get_settings()
    headers = {"Accept": "application/json"}

    if settings.jira_pat:
        headers["Authorization"] = f"Bearer {settings.jira_pat}"
        return headers, None

    if settings.jira_email and settings.jira_api_token:
        return headers, (settings.jira_email, settings.jira_api_token)

    raise ValueError("Jira auth not configured. Set JIRA_PAT or JIRA_EMAIL/JIRA_API_TOKEN")


def fetch_jira_issues() -> list[JiraIssue]:
    settings = get_settings()
    if not settings.jira_base_url:
        raise ValueError("JIRA_BASE_URL is required")

    headers, auth = _jira_auth_headers()
    issues: list[JiraIssue] = []

    start_at = 0
    max_results = 50
    total = 1

    while start_at < total:
        response = requests.get(
            f"{settings.jira_base_url.rstrip('/')}/rest/api/3/search",
            headers=headers,
            auth=auth,
            params={
                "jql": settings.jira_jql,
                "startAt": start_at,
                "maxResults": max_results,
                "fields": "summary,description,comment,created,updated,labels,components",
            },
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        total = int(payload.get("total", 0))

        for item in payload.get("issues", []):
            key = str(item.get("key", ""))
            fields = item.get("fields", {})
            summary = str(fields.get("summary", ""))
            description = _adf_to_text(fields.get("description", ""))

            comment_items = fields.get("comment", {}).get("comments", [])
            comments = [_adf_to_text(comment.get("body", "")) for comment in comment_items]

            issues.append(
                JiraIssue(
                    key=key,
                    summary=summary,
                    description=description,
                    comments=[comment for comment in comments if comment],
                    created_at=_parse_jira_dt(fields.get("created")),
                    raw=item,
                )
            )

        start_at += max_results

    return issues


def ingest_jira(db: Session, project_id: int) -> dict[str, int]:
    issues = fetch_jira_issues()
    created_sources = 0
    created_chunks = 0
    skipped_chunks = 0
    pending_chunks: list[Chunk] = []

    settings = get_settings()
    base = settings.jira_base_url.rstrip("/")

    for issue in issues:
        if not issue.key:
            continue

        source = db.scalar(
            select(Source).where(
                Source.project_id == project_id,
                Source.source_type == "jira",
                Source.external_id == issue.key,
            )
        )

        issue_url = f"{base}/browse/{issue.key}" if base else None
        if source is None:
            source = Source(
                project_id=project_id,
                source_type="jira",
                external_id=issue.key,
                external_url=issue_url,
                title=f"{issue.key}: {issue.summary}",
                created_at=issue.created_at,
                raw_json=issue.raw,
            )
            db.add(source)
            db.flush()
            created_sources += 1
        else:
            source.external_url = issue_url
            source.title = f"{issue.key}: {issue.summary}"
            source.raw_json = issue.raw

        combined = "\n\n".join(
            [
                f"Issue: {issue.key}",
                f"Summary: {issue.summary}",
                f"Description: {issue.description}",
                "Comments:\n" + "\n".join(issue.comments),
            ]
        )

        for payload in chunk_text(combined):
            exists = db.scalar(select(Chunk.id).where(Chunk.content_hash == payload.content_hash))
            if exists:
                skipped_chunks += 1
                continue

            chunk = Chunk(
                source_id=source.id,
                chunk_index=payload.index,
                content=payload.text,
                content_hash=payload.content_hash,
                metadata_json={
                    "source_type": "jira",
                    "issue_key": issue.key,
                },
            )
            db.add(chunk)
            db.flush()
            pending_chunks.append(chunk)
            created_chunks += 1

    if pending_chunks:
        vectors = embed_texts([chunk.content for chunk in pending_chunks])
        for chunk, vector in zip(pending_chunks, vectors, strict=True):
            db.add(Embedding(chunk_id=chunk.id, vector=vector))

    db.commit()
    return {
        "sources_ingested": created_sources,
        "chunks_ingested": created_chunks,
        "chunks_skipped": skipped_chunks,
    }
