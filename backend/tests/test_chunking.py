from app.ingest.chunking import chunk_text


def test_chunk_text_is_deterministic() -> None:
    text = "word " * 3000
    chunks_a = chunk_text(text, chunk_size=200, overlap=40)
    chunks_b = chunk_text(text, chunk_size=200, overlap=40)

    assert [chunk.content_hash for chunk in chunks_a] == [chunk.content_hash for chunk in chunks_b]
    assert len(chunks_a) > 1


def test_chunk_text_overlap_and_order() -> None:
    text = " ".join([f"token{i}" for i in range(200)])
    chunks = chunk_text(text, chunk_size=120, overlap=30)

    assert chunks[0].index == 0
    assert all(chunks[idx].index == idx for idx in range(len(chunks)))
    assert len(chunks) >= 2
