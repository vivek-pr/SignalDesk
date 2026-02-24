from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.ingest.jira_api import ingest_jira
from app.ingest.slack_export import ingest_slack_export
from app.security import AuthorizationError, ensure_user_project_access

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


class SlackIngestRequest(BaseModel):
    project_id: int
    user_id: int
    folder_path: str | None = None
    zip_path: str | None = None


class JiraIngestRequest(BaseModel):
    project_id: int
    user_id: int


DbSession = Annotated[Session, Depends(get_db)]


@router.post("/slack_export")
def ingest_slack(payload: SlackIngestRequest, db: DbSession) -> dict[str, int | str]:
    try:
        ensure_user_project_access(db, payload.user_id, payload.project_id)
        result = ingest_slack_export(
            db=db,
            project_id=payload.project_id,
            folder_path=payload.folder_path,
            zip_path=payload.zip_path,
        )
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "ok", **result}


@router.post("/slack_export/upload")
def ingest_slack_upload(
    project_id: Annotated[int, Form(...)],
    user_id: Annotated[int, Form(...)],
    file: Annotated[UploadFile, File(...)],
    db: DbSession,
) -> dict[str, int | str]:
    zip_path: Path | None = None
    try:
        ensure_user_project_access(db, user_id, project_id)

        suffix = Path(file.filename or "upload.zip").suffix or ".zip"
        with NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(file.file.read())
            zip_path = Path(tmp.name)

        result = ingest_slack_export(
            db=db,
            project_id=project_id,
            zip_path=str(zip_path),
        )
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if zip_path is not None:
            zip_path.unlink(missing_ok=True)
        file.file.close()
    return {"status": "ok", **result}


@router.post("/jira")
def ingest_jira_endpoint(payload: JiraIngestRequest, db: DbSession) -> dict[str, int | str]:
    try:
        ensure_user_project_access(db, payload.user_id, payload.project_id)
        result = ingest_jira(db=db, project_id=payload.project_id)
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "ok", **result}
