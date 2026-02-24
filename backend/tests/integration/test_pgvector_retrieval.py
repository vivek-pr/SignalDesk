from __future__ import annotations

import os
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.models import Base, Chunk, Embedding, Organization, Project, Source, User
from app.rag.retrieve import retrieve_chunks


def _mkvec(x: float, y: float) -> list[float]:
    vec = [0.0] * 3072
    vec[0] = x
    vec[1] = y
    return vec


@pytest.fixture(scope="module")
def pg_session() -> Session:
    db_url = os.getenv("TEST_DATABASE_URL")
    if not db_url:
        pytest.skip("set TEST_DATABASE_URL to run pgvector integration tests")

    engine = create_engine(db_url, pool_pre_ping=True)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)

    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        engine.dispose()


@pytest.mark.integration
def test_retrieve_chunks_pgvector_order(pg_session: Session) -> None:
    org = Organization(name="Integration Org")
    pg_session.add(org)
    pg_session.flush()

    user = User(org_id=org.id, email="integration@example.com", display_name="Integration")
    pg_session.add(user)
    pg_session.flush()

    project = Project(org_id=org.id, name="Integration Project")
    pg_session.add(project)
    pg_session.flush()

    source_a = Source(
        project_id=project.id,
        source_type="jira",
        external_id="INT-1",
        external_url="https://jira.example.com/browse/INT-1",
        title="INT-1",
        created_at=datetime.now(UTC),
        raw_json={},
    )
    source_b = Source(
        project_id=project.id,
        source_type="slack_export",
        external_id="ops:1",
        external_url=None,
        title="Ops message",
        created_at=datetime.now(UTC),
        raw_json={},
    )
    pg_session.add_all([source_a, source_b])
    pg_session.flush()

    chunk_a = Chunk(
        source_id=source_a.id,
        chunk_index=0,
        content="Primary incident timeline",
        content_hash="hash_int_1",
        metadata_json={"source_type": "jira"},
    )
    chunk_b = Chunk(
        source_id=source_b.id,
        chunk_index=0,
        content="Random team chat",
        content_hash="hash_int_2",
        metadata_json={"source_type": "slack_export"},
    )
    pg_session.add_all([chunk_a, chunk_b])
    pg_session.flush()

    pg_session.add_all(
        [
            Embedding(chunk_id=chunk_a.id, vector=_mkvec(1.0, 0.0)),
            Embedding(chunk_id=chunk_b.id, vector=_mkvec(0.0, 1.0)),
        ]
    )
    pg_session.commit()

    results = retrieve_chunks(
        db=pg_session,
        query_vector=_mkvec(1.0, 0.0),
        project_id=project.id,
        top_k=2,
    )

    assert len(results) == 2
    assert results[0].chunk_id == chunk_a.id
    assert results[0].source_type == "jira"
