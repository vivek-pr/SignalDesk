from app.rag.answer import format_citations
from app.rag.retrieve import RetrievedChunk


def test_format_citations_shape() -> None:
    chunks = [
        RetrievedChunk(
            chunk_id=1,
            source_type="jira",
            title="ABC-123: Example",
            external_url="https://jira.local/browse/ABC-123",
            snippet="Investigate latency spikes",
            score=0.9,
        )
    ]

    citations = format_citations(chunks)

    assert citations == [
        {
            "source_type": "jira",
            "title": "ABC-123: Example",
            "external_url": "https://jira.local/browse/ABC-123",
            "snippet": "Investigate latency spikes",
        }
    ]
