import uuid
from typing import Annotated

from fastapi import Depends, Request

from systemcraft.config import get_settings
from systemcraft.db import DbSession
from systemcraft.errors import ForbiddenError, NotFoundError, UnauthorizedError
from systemcraft.models import Role, User, WorkspaceMember
from systemcraft.security import decode_access_token
from systemcraft.services.workspaces import get_membership

ROLE_RANK = {Role.VIEWER: 0, Role.MEMBER: 1, Role.ADMIN: 2, Role.OWNER: 3}


def get_current_user(request: Request, db: DbSession) -> User:
    token = request.cookies.get(get_settings().access_cookie_name)
    user_id = decode_access_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise UnauthorizedError("Not authenticated")
    return user


def require_role(minimum: Role):
    def dependency(
        workspace_id: uuid.UUID, user: CurrentUser, db: DbSession
    ) -> WorkspaceMember:
        membership = get_membership(db, workspace_id, user.id)
        if membership is None:
            raise NotFoundError("Workspace not found")
        if ROLE_RANK[membership.role] < ROLE_RANK[minimum]:
            raise ForbiddenError(f"This action requires the {minimum.value} role")
        return membership

    return dependency


CurrentUser = Annotated[User, Depends(get_current_user)]

ViewerAccess = Annotated[WorkspaceMember, Depends(require_role(Role.VIEWER))]
MemberAccess = Annotated[WorkspaceMember, Depends(require_role(Role.MEMBER))]
AdminAccess = Annotated[WorkspaceMember, Depends(require_role(Role.ADMIN))]
OwnerAccess = Annotated[WorkspaceMember, Depends(require_role(Role.OWNER))]
