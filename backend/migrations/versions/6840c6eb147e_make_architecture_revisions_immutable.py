"""make architecture revisions immutable

Revision ID: 6840c6eb147e
Revises: f9c92a9d4008
Create Date: 2027-01-02 14:55:37.995807

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "6840c6eb147e"
down_revision: str | Sequence[str] | None = "f9c92a9d4008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
        CREATE FUNCTION prevent_revision_update() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'architecture_revisions rows are immutable';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER architecture_revisions_no_update
        BEFORE UPDATE ON architecture_revisions
        FOR EACH ROW EXECUTE FUNCTION prevent_revision_update();
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "DROP TRIGGER architecture_revisions_no_update ON architecture_revisions"
    )
    op.execute("DROP FUNCTION prevent_revision_update()")
