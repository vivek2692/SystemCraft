import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from systemcraft.errors import ConflictError, ForbiddenError, NotFoundError
from systemcraft.models import Role, User, WorkspaceMember
from systemcraft.schemas.workspaces import MemberAdd, MemberOut, MemberRoleUpdate
from systemcraft.services.workspaces import get_membership


def _out(member: WorkspaceMember) -> MemberOut:
    return MemberOut(
        user_id=member.user_id,
        email=member.user.email,
        display_name=member.user.display_name,
        role=member.role,
    )


def _check_can_manage(
    actor: WorkspaceMember, current: Role | None, new: Role | None
) -> None:
    if current == Role.OWNER:
        raise ForbiddenError("The owner's membership cannot be changed")
    if Role.ADMIN in (current, new) and actor.role != Role.OWNER:
        raise ForbiddenError("Only the owner can grant or revoke the admin role")


def _get_target(
    db: Session, workspace_id: uuid.UUID, user_id: uuid.UUID
) -> WorkspaceMember:
    member = get_membership(db, workspace_id, user_id)
    if member is None:
        raise NotFoundError("Member not found")
    return member


def list_members(db: Session, workspace_id: uuid.UUID) -> list[MemberOut]:
    rows = db.scalars(
        select(WorkspaceMember)
        .options(joinedload(WorkspaceMember.user))
        .where(WorkspaceMember.workspace_id == workspace_id)
        .order_by(WorkspaceMember.created_at)
    )
    return [_out(m) for m in rows]


def add_member(
    db: Session, workspace_id: uuid.UUID, actor: WorkspaceMember, data: MemberAdd
) -> MemberOut:
    user = db.scalar(
        select(User).where(User.email == data.email, User.is_active.is_(True))
    )
    if user is None:
        raise NotFoundError("No registered user with that email")
    _check_can_manage(actor, None, data.role)
    member = WorkspaceMember(workspace_id=workspace_id, user_id=user.id, role=data.role)
    db.add(member)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("User is already a member of this workspace") from None
    return _out(member)


def change_role(
    db: Session,
    workspace_id: uuid.UUID,
    actor: WorkspaceMember,
    user_id: uuid.UUID,
    data: MemberRoleUpdate,
) -> MemberOut:
    target = _get_target(db, workspace_id, user_id)
    _check_can_manage(actor, target.role, data.role)
    target.role = data.role
    db.commit()
    return _out(target)


def remove_member(
    db: Session, workspace_id: uuid.UUID, actor: WorkspaceMember, user_id: uuid.UUID
) -> None:
    target = _get_target(db, workspace_id, user_id)
    _check_can_manage(actor, target.role, None)
    db.delete(target)
    db.commit()
