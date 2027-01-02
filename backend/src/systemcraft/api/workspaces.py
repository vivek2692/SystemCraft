from fastapi import APIRouter

from systemcraft.api.deps import CurrentUser
from systemcraft.db import DbSession
from systemcraft.schemas.workspaces import WorkspaceCreate, WorkspaceOut
from systemcraft.services import workspaces as workspace_service

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceOut, status_code=201)
def create_workspace(body: WorkspaceCreate, user: CurrentUser, db: DbSession):
    return workspace_service.create_workspace(db, user, body)


@router.get("", response_model=list[WorkspaceOut])
def list_workspaces(user: CurrentUser, db: DbSession):
    return workspace_service.list_workspaces(db, user)
