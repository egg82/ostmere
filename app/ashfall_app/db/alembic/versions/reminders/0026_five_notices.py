"""What came about in a town since its player's last visit, and which kinds of it a device takes. Expand only: the build before this one
reads and writes none of it, and every device row it writes has after_hours, hands_free or story set. It clears no row of town_news when
the player comes back; the town's written_at tells that such a row is over (tables.town_news)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY, TIMESTAMP

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None

SOMETHING_ON = "ck_reminder_devices_something_on"


def upgrade() -> None:
    op.create_table(
        "town_news",
        sa.Column("account_id", sa.BigInteger, sa.ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("what", sa.Text, primary_key=True),
        sa.Column("visit", TIMESTAMP(timezone=True), nullable=False),
        sa.Column("at", TIMESTAMP(timezone=True), nullable=False),
    )
    for kind in ("trip", "project", "needs"):
        op.add_column("reminder_devices", sa.Column(kind, sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("reminder_devices", sa.Column("told", ARRAY(sa.Text), nullable=False, server_default=sa.text("'{}'::text[]")))
    op.add_column("reminder_devices", sa.Column("told_at", TIMESTAMP(timezone=True), nullable=True))
    op.drop_constraint(SOMETHING_ON, "reminder_devices")
    op.create_check_constraint(SOMETHING_ON, "reminder_devices",
                               "after_hours IS NOT NULL OR hands_free OR story OR trip OR project OR needs")


def downgrade() -> None:
    op.drop_constraint(SOMETHING_ON, "reminder_devices")
    op.execute("DELETE FROM reminder_devices WHERE after_hours IS NULL AND NOT hands_free AND NOT story")
    op.create_check_constraint(SOMETHING_ON, "reminder_devices", "after_hours IS NOT NULL OR hands_free OR story")
    for column in ("told_at", "told", "needs", "project", "trip"):
        op.drop_column("reminder_devices", column)
    op.drop_table("town_news")
