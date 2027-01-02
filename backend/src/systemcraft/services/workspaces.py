import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from systemcraft.models import Role, User, Workspace, WorkspaceMember
from systemcraft.schemas.workspaces import WorkspaceCreate, WorkspaceOut


def create_workspace(db: Session, user: User, data: WorkspaceCreate) -> WorkspaceOut:
    workspace = Workspace(name=data.name)
    workspace.members.append(WorkspaceMember(user_id=user.id, role=Role.OWNER))
    db.add(workspace)
    db.commit()
    return WorkspaceOut(id=workspace.id, name=workspace.name, role=Role.OWNER)


def list_workspaces(db: Session, user: User) -> list[WorkspaceOut]:
    rows = db.execute(
        select(Workspace, WorkspaceMember.role)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == user.id)
        .order_by(Workspace.name)
    ).all()
    return [WorkspaceOut(id=w.id, name=w.name, role=r) for w, r in rows]


def get_membership(
    db: Session, workspace_id: uuid.UUID, user_id: uuid.UUID
) -> WorkspaceMember | None:
    return db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
    )
