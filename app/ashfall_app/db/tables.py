"""The schema as the app's queries see it. Migrations (alembic/versions) build it and never import this file; a test
(tests/db/test_shape.py) holds the two equal.

Ids are identity columns, so an id is never handed out twice, even after its row is deleted. Wall times are timestamptz
written from the app's clock, never a default in SQL; engine times (`at`, `game_time`, `ended_at`) are the engine's own
integer clock. Text sorts by byte: the database is created with C collation and migrate refuses any other."""

from datetime import datetime

from sqlalchemy import (
    BigInteger, Boolean, CheckConstraint, Column, Date, ForeignKey, Identity, Index, Integer, LargeBinary, MetaData,
    PrimaryKeyConstraint, Table, Text, UniqueConstraint, text,
)
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP

metadata = MetaData()

_EMPTY = text("'{}'::jsonb")


def _when(name: str, nullable: bool = False) -> Column[datetime]:
    return Column(name, TIMESTAMP(timezone=True), nullable=nullable)


accounts = Table(
    "accounts", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    _when("created_at"),
    _when("last_seen_at"),
    Column("presentation", JSONB, nullable=False, server_default=_EMPTY),
    # Recovery words, only as "s1$" + scrypt (accounts/words.py): unique, since the words alone find their account.
    Column("words_hash", LargeBinary, nullable=True, unique=True),
    _when("words_made_at", nullable=True),
    # The player's lessons setting: on until they turn lessons off for every game of the account.
    Column("lessons", Boolean, nullable=False, server_default=text("true")),
    Index("ix_accounts_last_seen_at", "last_seen_at"),
)

# A transfer code, only as "h1$" + its HMAC under ASHFALL_JOIN_KEY (accounts/codes.py). Deleted when used, replaced by
# the account's next, or swept a batch at a time once expired by whoever makes the next code.
transfer_codes = Table(
    "transfer_codes", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("code_hash", LargeBinary, nullable=False, unique=True),
    _when("created_at"),
    _when("expires_at"),
    Index("ix_transfer_codes_account_id", "account_id"),
    Index("ix_transfer_codes_expires_at", "expires_at"),
)

sessions = Table(
    "sessions", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("token_hash", LargeBinary, nullable=False, unique=True),
    _when("created_at"),
    _when("last_seen_at"),
    Column("label", Text, nullable=True),
    Index("ix_sessions_account_id", "account_id"),
)

# A save outlives a session, so deleting an account with saves is refused rather than cascaded: a device join moves
# them first (docs/decisions.md, "A plain browser game"). Deleting a save is `deleted_at`; the row is deleted for good
# once it has been held long enough (saves/games.py).
saves = Table(
    "saves", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("account_id", BigInteger, ForeignKey("accounts.id"), nullable=False),
    _when("created_at"),
    _when("started_at"),
    _when("updated_at"),
    Column("state", Text, nullable=False),
    Column("format", Integer, nullable=False),
    Column("rules_digest", Text, nullable=False),
    Column("decisions", Integer, nullable=False),
    Column("game_time", BigInteger, nullable=False),
    Column("ended_at", BigInteger, nullable=True),
    _when("deleted_at", nullable=True),
    # The build that last wrote the save, and the release it wrote it under (saves/ruleset.py `build_release`): a pod
    # of an earlier release must not write over it.
    Column("build", Text, nullable=True),
    Column("release", Integer, nullable=True),
    # The save's number among its account's games (null: begun by a build before numbers, until next written), and
    # the Camp levels it had landed when last written (null: not written since a build that keeps it).
    Column("number", Integer, nullable=True),
    Column("camp_level", Integer, nullable=True),
    # What the rules did lately (saves/ruleruns.py): null until a write of a build that keeps it.
    Column("rule_runs", JSONB, nullable=True),
    # The player's own earlier best per goal, set when a mix is saved (saves/mixbest.py): null until one is.
    Column("mix_best", JSONB, nullable=True),
    # What the page keeps about this save's teaching (api/contract/wire/endpoints.txt, SavePresentation): it only grows.
    Column("presentation", JSONB, nullable=False, server_default=_EMPTY),
    # The hands-free notice (saves/handsfree.py): the kept forecast's hands-free instant (game seconds, and the wall
    # time it maps to), the game time that forecast reached (null: none kept since the last decision), and the instant
    # a notice was sent for.
    Column("hands_free_at", BigInteger, nullable=True),
    _when("hands_free_wall", nullable=True),
    Column("hands_free_until", BigInteger, nullable=True),
    Column("hands_free_sent", BigInteger, nullable=True),
    Index("ix_saves_account_id", "account_id"),
    Index("ix_saves_deleted_at", "deleted_at", postgresql_where=text("deleted_at IS NOT NULL")),
)

save_lines = Table(
    "save_lines", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("n", Integer, primary_key=True),
    Column("at", BigInteger, nullable=False),
    Column("key", Text, nullable=False),
)

save_decisions = Table(
    "save_decisions", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("n", Integer, primary_key=True),
    Column("at", BigInteger, nullable=False),
    _when("wall"),
    Column("kind", Text, nullable=False),
    Column("verb", JSONB, nullable=False),
    Column("rules_digest", Text, nullable=False),
    Column("context", JSONB, nullable=True),
    Index("ix_save_decisions_save_id_kind_at", "save_id", "kind", "at"),
)

save_snapshots = Table(
    "save_snapshots", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("day", Integer, primary_key=True),
    Column("state", Text, nullable=False),
    Column("rules_digest", Text, nullable=False),
    Column("decisions", Integer, nullable=False),
)

# The manifest (engine design/savefile/saves-across-releases.txt, "Manifest") of each rules digest a build has played under, as canonical JSON text: a
# save or snapshot whose state leaves its manifest out is read with its digest's (db/stored/manifests.py).
save_manifests = Table(
    "save_manifests", metadata,
    Column("rules_digest", Text, primary_key=True),
    Column("manifest", Text, nullable=False),
)

# A save's catch-up computed ahead while its player is away (saves/ahead.py): the save as stored (`base`, a digest of the
# row a step would load) advanced under `rules_digest` to `game_time`, with that advance's lines and the rule runs it
# leaves. A step that loads the very row continues from it; any other row makes it stale. Rewritten by the job, never
# history: it goes with its save.
save_ahead = Table(
    "save_ahead", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("base", Text, nullable=False),
    Column("rules_digest", Text, nullable=False),
    Column("release", Integer, nullable=False),
    Column("game_time", BigInteger, nullable=False),
    Column("state", Text, nullable=False),
    Column("lines", JSONB, nullable=False),
    Column("rule_runs", JSONB, nullable=True),
    _when("written_at"),
)

# The new game's save (saves/towns/), one for an account. `state` is its whole document; `rev` moves with every write of a request and `actions` with
# every action. An old game's rows in `saves` say nothing about it: nothing of theirs is carried over, and nothing of theirs goes.
towns = Table(
    "towns", metadata,
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True),
    Column("rev", BigInteger, nullable=False),
    Column("actions", BigInteger, nullable=False),
    Column("game_time", BigInteger, nullable=False),
    Column("state", Text, nullable=False),
    _when("started_at"),
    _when("written_at"),
)

# What happened (saves/towns/): each line of the new game once it has been on screen, as it was said. Only ever added to,
# in the transaction that writes the town it came from. `id` is the order said.
town_said = Table(
    "town_said", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("day", Integer, nullable=False),
    Column("line", Text, nullable=False),
    Index("ix_town_said_account_id_day_id", "account_id", "day", "id"),
)

# The journal's composed days (saves/journal.py): one per game day the save has begun, written or not, by the steps that
# carried the save through it. `notes` is the day's notes in page order, each {subject, slot, key}; `gap` is why the day
# broke off, null for a day written through or blank; `marks` the kinds of mark its page carries, in the order drawn;
# `through` the save time it was composed through, before the day's end while it is still being written. Earned history, never pruned; a step only appends to
# the notes and marks of a day still being written and sets its gap once (db/stored/step.py).
save_journal = Table(
    "save_journal", metadata,
    Column("save_id", BigInteger, ForeignKey("saves.id", ondelete="CASCADE"), primary_key=True),
    Column("day", Integer, primary_key=True),
    Column("notes", JSONB, nullable=False),
    Column("gap", Text, nullable=True),
    Column("marks", JSONB, nullable=False, server_default=text("'[]'::jsonb")),
    Column("through", BigInteger, nullable=False),
    CheckConstraint("gap IN ('busy', 'away')", name="ck_save_journal_gap"),
)

# One row per counted request. `who` is an HMAC-SHA256 of the client address under ASHFALL_RATE_KEY (never the
# address), an account's id, or one constant for a count across everyone; each kind's writer prunes its rows past the
# longest window it counts.
tries = Table(
    "tries", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("kind", Text, nullable=False),
    Column("who", LargeBinary, nullable=False),
    _when("at"),
    Index("ix_tries_kind_who_at", "kind", "who", "at"),
)

# What testers sent from the page (feedback/), read back by the owner (python -m ashfall_app.feedback). `account_id` and
# `save_id` are plain ids, not keys: the account may be pruned or the save deleted and the words stay. `last_line` is
# the internal text key of the save's newest log line. The writer deletes rows past its retention on insert.
feedback = Table(
    "feedback", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    _when("created_at"),
    Column("text", Text, nullable=False),
    Column("build", Text, nullable=False),
    Column("release", Integer, nullable=False),
    Column("account_id", BigInteger, nullable=True),
    Column("save_id", BigInteger, nullable=True),
    Column("game_time", BigInteger, nullable=True),
    Column("last_line", Text, nullable=True),
    Index("ix_feedback_created_at", "created_at"),
)

# A device with reminders on (reminders/); no row is off. `after_hours` null: the absence reminder is off and the
# hands-free notice (`hands_free`) on. `visited_at` is the player's last visit, `last_sent_at` the claim that sent this
# absence's one reminder (db/reminders.py). Rows whose visit is over 180 days old are deleted by the job that sends.
reminder_devices = Table(
    "reminder_devices", metadata,
    Column("id", BigInteger, Identity(always=True), primary_key=True),
    Column("account_id", BigInteger, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("endpoint", Text, nullable=False, unique=True),
    Column("p256dh", Text, nullable=False),
    Column("auth", Text, nullable=False),
    Column("after_hours", Integer, nullable=True),
    Column("tz", Text, nullable=False),
    Column("send_from_hour", Integer, nullable=False),
    Column("send_until_hour", Integer, nullable=False),
    _when("visited_at"),
    _when("last_sent_at", nullable=True),
    _when("created_at"),
    Column("hands_free", Boolean, nullable=False, server_default=text("false")),
    Column("story", Boolean, nullable=False, server_default=text("false")),
    _when("story_sent_at", nullable=True),
    CheckConstraint("send_from_hour BETWEEN 0 AND 23 AND send_until_hour BETWEEN 0 AND 23",
                    name="ck_reminder_devices_send_hours"),
    CheckConstraint("after_hours IS NOT NULL OR hands_free OR story", name="ck_reminder_devices_something_on"),
    Index("ix_reminder_devices_account_id", "account_id"),
    Index("ix_reminder_devices_visited_at", "visited_at"),
)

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
