from sqlalchemy import select

from app.db import SessionLocal
from app.models import Organization, Project, User


def main() -> None:
    session = SessionLocal()
    try:
        org = session.scalar(select(Organization).where(Organization.name == "SignalDesk Demo Org"))
        if org is None:
            org = Organization(name="SignalDesk Demo Org")
            session.add(org)
            session.flush()

        user = session.scalar(select(User).where(User.email == "demo@signaldesk.local"))
        if user is None:
            user = User(org_id=org.id, email="demo@signaldesk.local", display_name="Demo User")
            session.add(user)
            session.flush()

        project = session.scalar(select(Project).where(Project.name == "SignalDesk Demo Project"))
        if project is None:
            project = Project(org_id=org.id, name="SignalDesk Demo Project")
            session.add(project)
            session.flush()

        session.commit()

        print(f"organization_id={org.id}")
        print(f"user_id={user.id}")
        print(f"project_id={project.id}")
    finally:
        session.close()


if __name__ == "__main__":
    main()
