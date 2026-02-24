from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project, User


class AuthorizationError(Exception):
    pass


def ensure_user_project_access(db: Session, user_id: int, project_id: int) -> None:
    user = db.scalar(select(User).where(User.id == user_id))
    project = db.scalar(select(Project).where(Project.id == project_id))

    if user is None or project is None:
        raise AuthorizationError("user or project not found")
    if user.org_id != project.org_id:
        raise AuthorizationError("user is not authorized for this project")
