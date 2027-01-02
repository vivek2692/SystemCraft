import uuid

from fastapi import APIRouter, Response

from systemcraft.api.deps import CurrentUser, MemberAccess, ViewerAccess
from systemcraft.db import DbSession
from systemcraft.domain.architecture import ArchitectureGraph
from systemcraft.domain.validation import has_errors, validate_graph
from systemcraft.schemas.architectures import (
    ArchitectureCreate,
    ArchitectureDetail,
    ArchitectureSummary,
    DraftUpdate,
    RevisionCreate,
    RevisionDetail,
    RevisionSummary,
    ValidationResult,
)
from systemcraft.services import architectures as svc

router = APIRouter(
    prefix="/workspaces/{workspace_id}/projects/{project_id}/architectures",
    tags=["architectures"],
)
validate_router = APIRouter(
    prefix="/workspaces/{workspace_id}/architectures", tags=["architectures"]
)


@validate_router.post("/validate", response_model=ValidationResult)
def validate(workspace_id: uuid.UUID, body: ArchitectureGraph, _: ViewerAccess):
    issues = validate_graph(body)
    return ValidationResult(valid=not has_errors(issues), issues=issues)


@router.post("", response_model=ArchitectureDetail, status_code=201)
def create_architecture(
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    body: ArchitectureCreate,
    _: MemberAccess,
    user: CurrentUser,
    db: DbSession,
):
    return svc.to_detail(
        svc.create_architecture(db, workspace_id, project_id, user, body)
    )


@router.get("", response_model=list[ArchitectureSummary])
def list_architectures(
    workspace_id: uuid.UUID, project_id: uuid.UUID, _: ViewerAccess, db: DbSession
):
    return svc.list_architectures(db, workspace_id, project_id)


@router.get("/{architecture_id}", response_model=ArchitectureDetail)
def get_architecture(
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    architecture_id: uuid.UUID,
    _: ViewerAccess,
    db: DbSession,
):
    return svc.to_detail(
        svc.get_architecture(db, workspace_id, project_id, architecture_id)
    )


@router.patch("/{architecture_id}/draft", response_model=ArchitectureDetail)
def update_draft(
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    architecture_id: uuid.UUID,
    body: DraftUpdate,
    _: MemberAccess,
    db: DbSession,
):
    architecture = svc.get_architecture(db, workspace_id, project_id, architecture_id)
    return svc.to_detail(svc.update_draft(db, architecture, body))


@router.get("/{architecture_id}/export", response_model=ArchitectureGraph)
def export_architecture(
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    architecture_id: uuid.UUID,
    response: Response,
    _: ViewerAccess,
    db: DbSession,
):
    architecture = svc.get_architecture(db, workspace_id, project_id, architecture_id)
    response.headers["Content-Disposition"] = (
        f'attachment; filename="architecture-{architecture.id}.json"'
    )
    return ArchitectureGraph.model_validate(architecture.draft)


@router.post(
    "/{architecture_id}/revisions", response_model=RevisionSummary, status_code=201
)
def create_revision(
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    architecture_id: uuid.UUID,
    body: RevisionCreate,
    _: MemberAccess,
    user: CurrentUser,
    db: DbSession,
):
    architecture = svc.get_architecture(db, workspace_id, project_id, architecture_id)
    return svc.create_revision(db, architecture, user, body)


@router.get("/{architecture_id}/revisions", response_model=list[RevisionSummary])
def list_revisions(
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    architecture_id: uuid.UUID,
    _: ViewerAccess,
    db: DbSession,
):
    architecture = svc.get_architecture(db, workspace_id, project_id, architecture_id)
    return svc.list_revisions(db, architecture)


@router.get(
    "/{architecture_id}/revisions/{revision_number}", response_model=RevisionDetail
)
def get_revision(
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    architecture_id: uuid.UUID,
    revision_number: int,
    _: ViewerAccess,
    db: DbSession,
):
    architecture = svc.get_architecture(db, workspace_id, project_id, architecture_id)
    return svc.get_revision(db, architecture, revision_number)
