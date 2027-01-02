import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from systemcraft.errors import NotFoundError
from systemcraft.models import Project
from systemcraft.schemas.workspaces import ProjectCreate, ProjectUpdate


def create_project(
    db: Session, workspace_id: uuid.UUID, data: ProjectCreate
) -> Project:
    project = Project(workspace_id=workspace_id, **data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def list_projects(db: Session, workspace_id: uuid.UUID) -> list[Project]:
    return list(
        db.scalars(
            select(Project)
            .where(Project.workspace_id == workspace_id)
            .order_by(Project.created_at)
        )
    )


def get_project(db: Session, workspace_id: uuid.UUID, project_id: uuid.UUID) -> Project:
    project = db.scalar(
        select(Project).where(
            Project.id == project_id, Project.workspace_id == workspace_id
        )
    )
    if project is None:
        raise NotFoundError("Project not found")
    return project


def update_project(db: Session, project: Project, data: ProjectUpdate) -> Project:
    changes = data.model_dump(exclude_unset=True)
    if changes.get("name") is None:
        changes.pop("name", None)
    for field, value in changes.items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project: Project) -> None:
    db.delete(project)
    db.commit()
