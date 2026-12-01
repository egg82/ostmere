"""Each save's count of the writer's earlier jobs per kind (docs/decisions/writer.md, "Code chooses, the prompt
carries"): the k every bag of the save's next job of that kind draws at. It goes with its save. Expand only: no
running build reads the table."""

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "writer_draws",
        sa.Column("save_id", sa.BigInteger, sa.ForeignKey("saves.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("jobs", sa.Integer, nullable=False),
        sa.PrimaryKeyConstraint("save_id", "kind"),
    )


def downgrade() -> None:
    op.drop_table("writer_draws")
