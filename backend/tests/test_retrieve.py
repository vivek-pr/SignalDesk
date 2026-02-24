from app.rag.retrieve import cosine_similarity, rank_chunks_by_similarity


def test_cosine_similarity_expected_values() -> None:
    assert round(cosine_similarity([1, 0], [1, 0]), 5) == 1.0
    assert round(cosine_similarity([1, 0], [0, 1]), 5) == 0.0


def test_rank_chunks_by_similarity_sorts_desc() -> None:
    query = [1.0, 0.0]
    candidates = [
        (1, "jira", "A", None, "snippet a", [0.2, 0.8]),
        (2, "slack_export", "B", None, "snippet b", [1.0, 0.0]),
        (3, "jira", "C", None, "snippet c", [0.8, 0.2]),
    ]

    ranked = rank_chunks_by_similarity(query, candidates, top_k=2)

    assert [item.chunk_id for item in ranked] == [2, 3]
    assert ranked[0].score >= ranked[1].score
