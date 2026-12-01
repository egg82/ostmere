"""The story notice (docs/design/reminders.md, "The story notice"): a device row says whether it takes the notice and
when one last went. A row may now have only that kind on. Expand only: the build before this one never reads the new
columns, and every row it writes has after_hours or hands_free set."""

import sqlalchemy as sa
from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("reminder_devices", sa.Column("story", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("reminder_devices", sa.Column("story_sent_at", sa.TIMESTAMP(timezone=True), nullable=True))
    op.drop_constraint("ck_reminder_devices_something_on", "reminder_devices")
    op.create_check_constraint("ck_reminder_devices_something_on", "reminder_devices",
                               "after_hours IS NOT NULL OR hands_free OR story")


def downgrade() -> None:
    op.drop_constraint("ck_reminder_devices_something_on", "reminder_devices")
    op.execute("DELETE FROM reminder_devices WHERE after_hours IS NULL AND NOT hands_free")
    op.create_check_constraint("ck_reminder_devices_something_on", "reminder_devices",
                               "after_hours IS NOT NULL OR hands_free")
    op.drop_column("reminder_devices", "story_sent_at")
    op.drop_column("reminder_devices", "story")
