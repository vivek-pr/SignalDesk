from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from app.rag.prompt import answer_system_prompt, build_context, ticket_draft_system_prompt
from app.rag.retrieve import RetrievedChunk
from app.settings import get_settings


def _client() -> OpenAI:
    settings = get_settings()
    kwargs: dict[str, object] = {
        "api_key": settings.openai_api_key,
        "timeout": settings.openai_timeout_seconds,
    }
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url
    return OpenAI(**kwargs)


def format_citations(chunks: list[RetrievedChunk]) -> list[dict[str, str | None]]:
    return [
        {
            "source_type": chunk.source_type,
            "title": chunk.title,
            "external_url": chunk.external_url,
            "snippet": chunk.snippet,
        }
        for chunk in chunks
    ]


def _chat_completion(system_prompt: str, user_prompt: str) -> str:
    settings = get_settings()
    response = _client().chat.completions.create(
        model=settings.openai_chat_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
    )
    content = response.choices[0].message.content
    return content or ""


def generate_answer(query: str, chunks: list[RetrievedChunk]) -> str:
    context = build_context(chunks)
    prompt = f"Question:\n{query}\n\nContext:\n{context}"
    return _chat_completion(answer_system_prompt(), prompt)


def generate_ticket_draft(context_query: str, chunks: list[RetrievedChunk]) -> dict[str, Any]:
    context = build_context(chunks)
    prompt = f"Context query:\n{context_query}\n\nEvidence:\n{context}"
    raw = _chat_completion(ticket_draft_system_prompt(), prompt)

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {
            "summary": context_query[:100],
            "description": raw,
            "acceptance_criteria": [],
            "labels": ["signaldesk-generated"],
            "components": [],
            "risks": [],
            "dependencies": [],
        }

    return {
        "summary": str(parsed.get("summary", context_query[:100])),
        "description": str(parsed.get("description", "")),
        "acceptance_criteria": list(parsed.get("acceptance_criteria", [])),
        "labels": list(parsed.get("labels", [])),
        "components": list(parsed.get("components", [])),
        "risks": list(parsed.get("risks", [])),
        "dependencies": list(parsed.get("dependencies", [])),
    }
