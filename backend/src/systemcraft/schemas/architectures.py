import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from systemcraft.domain.architecture import ArchitectureGraph
from systemcraft.domain.validation import Issue
from systemcraft.schemas.workspaces import Name160


class ArchitectureCreate(BaseModel):
    name: Name160
    graph: ArchitectureGraph = Field(default_factory=ArchitectureGraph)


class DraftUpdate(BaseModel):
    graph: ArchitectureGraph
    expected_version: int = Field(ge=1)


class RevisionCreate(BaseModel):
    expected_version: int = Field(ge=1)
    message: str | None = Field(default=None, max_length=500)


class ArchitectureSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    draft_version: int
    created_at: datetime
    updated_at: datetime


class ArchitectureDetail(ArchitectureSummary):
    graph: ArchitectureGraph
    issues: list[Issue]


class RevisionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    revision_number: int
    message: str | None
    catalog_version: str
    created_by_id: uuid.UUID | None
    created_at: datetime


class RevisionDetail(RevisionSummary):
    snapshot: ArchitectureGraph


class ValidationResult(BaseModel):
    valid: bool
    issues: list[Issue]
