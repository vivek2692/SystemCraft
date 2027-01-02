import uuid

from fastapi import APIRouter

from systemcraft.api.deps import AdminAccess, ViewerAccess
from systemcraft.db import DbSession
from systemcraft.schemas.workspaces import MemberAdd, MemberOut, MemberRoleUpdate
from systemcraft.services import members as member_service

router = APIRouter(prefix="/workspaces/{workspace_id}/members", tags=["members"])


@router.get("", response_model=list[MemberOut])
def list_members(workspace_id: uuid.UUID, _: ViewerAccess, db: DbSession):
    return member_service.list_members(db, workspace_id)


@router.post("", response_model=MemberOut, status_code=201)
def add_member(
    workspace_id: uuid.UUID, body: MemberAdd, actor: AdminAccess, db: DbSession
):
    return member_service.add_member(db, workspace_id, actor, body)


@router.patch("/{user_id}", response_model=MemberOut)
def change_role(
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    body: MemberRoleUpdate,
    actor: AdminAccess,
    db: DbSession,
):
    return member_service.change_role(db, workspace_id, actor, user_id, body)


@router.delete("/{user_id}", status_code=204)
def remove_member(
    workspace_id: uuid.UUID, user_id: uuid.UUID, actor: AdminAccess, db: DbSession
):
    member_service.remove_member(db, workspace_id, actor, user_id)
