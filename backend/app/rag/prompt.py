from app.rag.retrieve import RetrievedChunk


def build_context(chunks: list[RetrievedChunk]) -> str:
    lines: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        lines.append(
            "\n".join(
                [
                    f"[CITATION {idx}]",
                    f"source_type: {chunk.source_type}",
                    f"title: {chunk.title}",
                    f"external_url: {chunk.external_url or 'N/A'}",
                    f"snippet: {chunk.snippet}",
                ]
            )
        )
    return "\n\n".join(lines)


def answer_system_prompt() -> str:
    return (
        "You are SignalDesk, an Ops copilot. Answer only using the provided context. "
        "If context is insufficient, say what is missing. "
        "Always reference citations like [CITATION n]."
    )


def ticket_draft_system_prompt() -> str:
    return (
        "Generate a Jira ticket draft as strict JSON with keys: summary, description, "
        "acceptance_criteria (array), labels (array), components (array), "
        "risks (array), dependencies (array). "
        "Use concise engineering language and evidence from context citations where available."
    )
