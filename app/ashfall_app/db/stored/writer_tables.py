"""The writer's tables, of the same schema as `tables`."""
from sqlalchemy import BigInteger, Column, Date, ForeignKey, Identity, Integer, PrimaryKeyConstraint, Table, Text, UniqueConstraint

from ..tables import metadata

# The writer queue's counts for today (writer/counts.py): a world's weight from its visit and the calls it has spent.
# `save_id` is the queue's own text id, not a key: a deleted save's rows go with the day. Visiting deletes earlier days.
writer_day = Table(
    "writer_day", metadata,
    Column("day", Date, nullable=False),
    Column("save_id", Text, nullable=False),
    Column("weight", Integer, nullable=False),
    Column("spent", Integer, nullable=False),
    PrimaryKeyConstraint("day", "save_id"),
)

# Each save's count of the writer's earlier jobs per kind (writer/counts.py Draws): the k its next job of that kind
# draws its lens and pool items at. Goes with its save.
writer_draws = Table(
    "writer_draws", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), nullable=False),
    Column("kind", Text, nullable=False),
    Column("jobs", Integer, nullable=False),
    PrimaryKeyConstraint("save_id", "kind"),
)

# A writer job waiting for the jobs worker (db/writer_jobs.py): one per save, kind and game day, queued by the request
# that brought the day back (a return's presentation write) and deleted when the worker claims it. `returning`: the
# returns the save had before, its world's weight in the day's budget. Goes with its save.
writer_jobs = Table(
    "writer_jobs", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), nullable=False),
    Column("kind", Text, nullable=False),
    Column("day", Integer, nullable=False),
    Column("returning", Integer, nullable=False),
    UniqueConstraint("save_id", "kind", "day", name="uq_writer_jobs_save_id_kind_day"),
)

# A line the writer wrote for a save's game day (db/writer_jobs.py), served with the save when it opens: `count` is the
# caller's count it was written for, so the page uses it only while the day still counts that many. Goes with its save.
writer_lines = Table(
    "writer_lines", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), nullable=False),
    Column("kind", Text, nullable=False),
    Column("day", Integer, nullable=False),
    Column("count", Integer, nullable=False),
    Column("text", Text, nullable=False),
    PrimaryKeyConstraint("save_id", "kind", "day"),
)
