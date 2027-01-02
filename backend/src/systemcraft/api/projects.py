import uuid

from fastapi import APIRouter

from systemcraft.api.deps import AdminAccess, MemberAccess, ViewerAccess
from systemcraft.db import DbSession
from systemcraft.schemas.workspaces import ProjectCreate, ProjectOut, ProjectUpdate
from systemcraft.services import projects as project_service

router = APIRouter(prefix="/workspaces/{workspace_id}/projects", tags=["projects"])


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    workspace_id: uuid.UUID, body: ProjectCreate, _: MemberAccess, db: DbSession
):
    return project_service.create_project(db, workspace_id, body)


@router.get("", response_model=list[ProjectOut])
def list_projects(workspace_id: uuid.UUID, _: ViewerAccess, db: DbSession):
    return project_service.list_projects(db, workspace_id)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    workspace_id: uuid.UUID, project_id: uuid.UUID, _: ViewerAccess, db: DbSession
):
    return project_service.get_project(db, workspace_id, project_id)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    body: ProjectUpdate,
    _: MemberAccess,
    db: DbSession,
):
    project = project_service.get_project(db, workspace_id, project_id)
    return project_service.update_project(db, project, body)


@router.delete("/{project_id}", status_code=204)
def delete_project(
    workspace_id: uuid.UUID, project_id: uuid.UUID, _: AdminAccess, db: DbSession
):
    project_service.delete_project(
        db, project_service.get_project(db, workspace_id, project_id)
    )
