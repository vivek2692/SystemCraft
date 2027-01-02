import copy
import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from systemcraft.domain.architecture import ArchitectureGraph
from systemcraft.domain.catalog import CATALOG_VERSION
from systemcraft.domain.validation import has_errors, validate_graph
from systemcraft.errors import ConflictError, GraphInvalidError, NotFoundError
from systemcraft.models import Architecture, ArchitectureRevision, Project, User
from systemcraft.schemas.architectures import (
    ArchitectureCreate,
    ArchitectureDetail,
    DraftUpdate,
    RevisionCreate,
)
from systemcraft.services.projects import get_project


def get_architecture(
    db: Session,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    architecture_id: uuid.UUID,
) -> Architecture:
    architecture = db.scalar(
        select(Architecture)
        .join(Project, Project.id == Architecture.project_id)
        .where(
            Architecture.id == architecture_id,
            Architecture.project_id == project_id,
            Project.workspace_id == workspace_id,
        )
    )
    if architecture is None:
        raise NotFoundError("Architecture not found")
    return architecture


def to_detail(architecture: Architecture) -> ArchitectureDetail:
    graph = ArchitectureGraph.model_validate(architecture.draft)
    return ArchitectureDetail(
        id=architecture.id,
        project_id=architecture.project_id,
        name=architecture.name,
        draft_version=architecture.draft_version,
        created_at=architecture.created_at,
        updated_at=architecture.updated_at,
        graph=graph,
        issues=validate_graph(graph),
    )


def create_architecture(
    db: Session,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID,
    user: User,
    data: ArchitectureCreate,
) -> Architecture:
    get_project(db, workspace_id, project_id)
    architecture = Architecture(
        project_id=project_id,
        name=data.name,
        draft=data.graph.model_dump(mode="json"),
        created_by_id=user.id,
    )
    db.add(architecture)
    db.commit()
    db.refresh(architecture)
    return architecture


def list_architectures(
    db: Session, workspace_id: uuid.UUID, project_id: uuid.UUID
) -> list[Architecture]:
    get_project(db, workspace_id, project_id)
    return list(
        db.scalars(
            select(Architecture)
            .where(Architecture.project_id == project_id)
            .order_by(Architecture.created_at)
        )
    )


def update_draft(
    db: Session, architecture: Architecture, data: DraftUpdate
) -> Architecture:
    result = db.execute(
        update(Architecture)
        .where(
            Architecture.id == architecture.id,
            Architecture.draft_version == data.expected_version,
        )
        .values(
            draft=data.graph.model_dump(mode="json"),
            draft_version=Architecture.draft_version + 1,
        )
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        db.rollback()
        db.refresh(architecture)
        raise ConflictError(
            "The draft was changed by someone else. Reload and try again.",
            details={"current_version": architecture.draft_version},
        )
    db.commit()
    db.refresh(architecture)
    return architecture


def create_revision(
    db: Session, architecture: Architecture, user: User, data: RevisionCreate
) -> ArchitectureRevision:
    locked = db.scalar(
        select(Architecture)
        .where(Architecture.id == architecture.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked.draft_version != data.expected_version:
        db.rollback()
        raise ConflictError(
            "The draft was changed by someone else. Reload and try again.",
            details={"current_version": locked.draft_version},
        )
    issues = validate_graph(ArchitectureGraph.model_validate(locked.draft))
    if has_errors(issues):
        db.rollback()
        raise GraphInvalidError(issues)

    latest = db.scalar(
        select(func.max(ArchitectureRevision.revision_number)).where(
            ArchitectureRevision.architecture_id == locked.id
        )
    )
    revision = ArchitectureRevision(
        architecture_id=locked.id,
        revision_number=(latest or 0) + 1,
        snapshot=copy.deepcopy(locked.draft),
        catalog_version=CATALOG_VERSION,
        message=data.message,
        created_by_id=user.id,
    )
    db.add(revision)
    db.commit()
    return revision


def list_revisions(
    db: Session, architecture: Architecture
) -> list[ArchitectureRevision]:
    return list(
        db.scalars(
            select(ArchitectureRevision)
            .where(ArchitectureRevision.architecture_id == architecture.id)
            .order_by(ArchitectureRevision.revision_number)
        )
    )


def get_revision(
    db: Session, architecture: Architecture, number: int
) -> ArchitectureRevision:
    revision = db.scalar(
        select(ArchitectureRevision).where(
            ArchitectureRevision.architecture_id == architecture.id,
            ArchitectureRevision.revision_number == number,
        )
    )
    if revision is None:
        raise NotFoundError("Revision not found")
    return revision
