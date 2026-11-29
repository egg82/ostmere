"""The writer's queued jobs and the lines they wrote (db/writer_jobs.py). A job waits in `writer_jobs` from the request
that queued it until the jobs worker claims it; a written line stays in `writer_lines`, one per save, kind and game
day. Both go with their save. Expand only: no running build reads either table."""

import sqlalchemy as sa
from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "writer_jobs",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        sa.Column("save_id", sa.BigInteger, sa.ForeignKey("saves.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("day", sa.Integer, nullable=False),
        sa.Column("returning", sa.Integer, nullable=False),
        sa.UniqueConstraint("save_id", "kind", "day", name="uq_writer_jobs_save_id_kind_day"),
    )
    op.create_table(
        "writer_lines",
        sa.Column("save_id", sa.BigInteger, sa.ForeignKey("saves.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("day", sa.Integer, nullable=False),
        sa.Column("count", sa.Integer, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.PrimaryKeyConstraint("save_id", "kind", "day"),
    )


def downgrade() -> None:
    op.drop_table("writer_lines")
    op.drop_table("writer_jobs")
