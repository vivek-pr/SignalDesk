from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class ChunkPayload:
    index: int
    text: str
    content_hash: str


def chunk_text(text: str, chunk_size: int = 4000, overlap: int = 600) -> list[ChunkPayload]:
    normalized = " ".join(text.split())
    if not normalized:
        return []

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks: list[ChunkPayload] = []
    start = 0
    index = 0
    length = len(normalized)

    while start < length:
        end = min(start + chunk_size, length)
        window = normalized[start:end]

        if end < length:
            split = window.rfind(" ")
            if split > int(chunk_size * 0.6):
                end = start + split
                window = normalized[start:end]

        payload = window.strip()
        if payload:
            content_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            chunks.append(ChunkPayload(index=index, text=payload, content_hash=content_hash))
            index += 1

        if end >= length:
            break
        start = max(end - overlap, 0)

    return chunks
