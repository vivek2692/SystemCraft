import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from systemcraft.models.base import Base, IdMixin, TimestampMixin


class Architecture(IdMixin, TimestampMixin, Base):
    __tablename__ = "architectures"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(160))
    draft: Mapped[dict] = mapped_column(JSONB)
    draft_version: Mapped[int] = mapped_column(default=1, server_default="1")
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), default=None
    )

    revisions: Mapped[list["ArchitectureRevision"]] = relationship(
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ArchitectureRevision.revision_number",
    )


class ArchitectureRevision(IdMixin, Base):
    __tablename__ = "architecture_revisions"
    __table_args__ = (UniqueConstraint("architecture_id", "revision_number"),)

    architecture_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("architectures.id", ondelete="CASCADE"), index=True
    )
    revision_number: Mapped[int]
    snapshot: Mapped[dict] = mapped_column(JSONB)
    catalog_version: Mapped[str] = mapped_column(String(20))
    message: Mapped[str | None] = mapped_column(String(500), default=None)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
