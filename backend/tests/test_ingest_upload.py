from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

import app.api.ingest as ingest_api
from app.db import get_db
from app.main import app


def test_slack_upload_endpoint(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_auth(db: object, user_id: int, project_id: int) -> None:
        captured["auth"] = (db, user_id, project_id)

    def fake_ingest(
        db: object,
        project_id: int,
        folder_path: str | None = None,
        zip_path: str | None = None,
    ) -> dict[str, int]:
        assert folder_path is None
        assert zip_path is not None
        assert Path(zip_path).exists()
        captured["ingest"] = (db, project_id, zip_path)
        return {"sources_ingested": 1, "chunks_ingested": 2, "chunks_skipped": 0}

    def override_db() -> object:
        yield "db-session"

    monkeypatch.setattr(ingest_api, "ensure_user_project_access", fake_auth)
    monkeypatch.setattr(ingest_api, "ingest_slack_export", fake_ingest)
    app.dependency_overrides[get_db] = override_db

    client = TestClient(app)
    response = client.post(
        "/api/ingest/slack_export/upload",
        data={"project_id": "10", "user_id": "20"},
        files={"file": ("export.zip", b"dummy-zip-bytes", "application/zip")},
    )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["sources_ingested"] == 1
    assert captured["auth"] == ("db-session", 20, 10)
