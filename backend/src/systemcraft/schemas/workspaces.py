import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from systemcraft.models import Role
from systemcraft.schemas.auth import NormalizedEmail

Name120 = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Name160 = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]


class WorkspaceCreate(BaseModel):
    name: Name120


class WorkspaceOut(BaseModel):
    id: uuid.UUID
    name: str
    role: Role


class ProjectCreate(BaseModel):
    name: Name160
    description: str | None = Field(default=None, max_length=2000)


class ProjectUpdate(BaseModel):
    name: Name160 | None = None
    description: str | None = Field(default=None, max_length=2000)


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime


def _not_owner(role: Role) -> Role:
    if role == Role.OWNER:
        raise ValueError("The owner role cannot be assigned")
    return role


class MemberAdd(BaseModel):
    email: NormalizedEmail
    role: Role

    _check_role = field_validator("role")(_not_owner)


class MemberRoleUpdate(BaseModel):
    role: Role

    _check_role = field_validator("role")(_not_owner)


class MemberOut(BaseModel):
    user_id: uuid.UUID
    email: str
    display_name: str
    role: Role
