from __future__ import annotations

import json
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ingest.chunking import chunk_text
from app.models import Chunk, Embedding, Source
from app.rag.embed import embed_texts


@dataclass(frozen=True)
class SlackMessage:
    channel: str
    ts: str
    text: str
    raw: dict[str, Any]


def _parse_ts(ts: str) -> datetime:
    try:
        value = float(ts)
    except ValueError:
        return datetime.now(UTC)
    return datetime.fromtimestamp(value, tz=UTC)


def _iter_slack_messages(root: Path) -> list[SlackMessage]:
    messages: list[SlackMessage] = []
    skip_files = {"channels.json", "users.json", "integration_logs.json"}

    for json_path in root.rglob("*.json"):
        if json_path.name in skip_files:
            continue
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, list):
            continue

        channel = json_path.parent.name
        for item in payload:
            if not isinstance(item, dict):
                continue
            text = str(item.get("text", "")).strip()
            ts = str(item.get("ts", "")).strip()
            if not ts or not text:
                continue
            messages.append(SlackMessage(channel=channel, ts=ts, text=text, raw=item))

    return messages


def _source_external_id(channel: str, ts: str) -> str:
    return f"{channel}:{ts}"


def ingest_slack_export(
    db: Session,
    project_id: int,
    folder_path: str | None = None,
    zip_path: str | None = None,
) -> dict[str, int]:
    if not folder_path and not zip_path:
        raise ValueError("either folder_path or zip_path is required")

    temp_dir: tempfile.TemporaryDirectory[str] | None = None

    if zip_path:
        temp_dir = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(zip_path, "r") as archive:
            archive.extractall(temp_dir.name)
        root = Path(temp_dir.name)
    else:
        root = Path(folder_path or "")

    if not root.exists():
        raise FileNotFoundError(f"path does not exist: {root}")

    parsed_messages = _iter_slack_messages(root)
    created_sources = 0
    created_chunks = 0
    skipped_chunks = 0

    pending_chunks: list[Chunk] = []

    for msg in parsed_messages:
        external_id = _source_external_id(msg.channel, msg.ts)
        source = db.scalar(
            select(Source).where(
                Source.project_id == project_id,
                Source.source_type == "slack_export",
                Source.external_id == external_id,
            )
        )
        if source is None:
            source = Source(
                project_id=project_id,
                source_type="slack_export",
                external_id=external_id,
                external_url=None,
                title=f"Slack #{msg.channel} {msg.ts}",
                created_at=_parse_ts(msg.ts),
                raw_json=msg.raw,
            )
            db.add(source)
            db.flush()
            created_sources += 1

        for payload in chunk_text(msg.text):
            chunk_exists = db.scalar(
                select(Chunk.id).where(Chunk.content_hash == payload.content_hash)
            )
            if chunk_exists:
                skipped_chunks += 1
                continue

            chunk = Chunk(
                source_id=source.id,
                chunk_index=payload.index,
                content=payload.text,
                content_hash=payload.content_hash,
                metadata_json={
                    "source_type": "slack_export",
                    "channel": msg.channel,
                    "ts": msg.ts,
                    "citation_hint": f"slack channel #{msg.channel} at ts {msg.ts}",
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

    if temp_dir is not None:
        temp_dir.cleanup()

    return {
        "sources_ingested": created_sources,
        "chunks_ingested": created_chunks,
        "chunks_skipped": skipped_chunks,
    }
