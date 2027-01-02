"""The entries of Next on the wire: a tap, a run of a line, a mix and what ends it, or the hours that an answer costs."""
from typing import Annotated, Literal

from pydantic import Field

from ..base import At, HandSeconds, Id, Price, Progress, Share, Thing, Units, Wire, Words


class StoreReached(Wire):
    kind: Literal["store"]
    store: Id
    name: Words
    level_units: Units


class ShareReached(Wire):
    kind: Literal["share"]
    store: Id
    name: Words
    share: Share


class SkillReached(Wire):
    kind: Literal["skill"]
    skill: Id
    name: Words
    level: int


class KeptStore(Wire):
    """A store that has too little for it and for what stands above it."""

    kept_store: Thing
    kept_for: Thing
    """The first job above that holds some of it."""


class TapRow(Wire):
    kind: Literal["tap"]
    card: Id
    name: Words
    times: int
    """How often it is still to be done, with the one under way. A step of a build is one time, and so is a whole bar that has no steps."""
    before_rules: bool
    """It has the one place before the rules: it is done at the end of the round or step under way, and then the rule goes on."""
    after_job: Thing | None
    """The rule's job that it waits for there, as `rule_after` names it. Null: it isn't there, or no rule has a job for the hands."""
    answered: bool
    """An answer picked it: it can't be moved or taken out."""
    lacks: list[Price]
    """The stores that keep it from starting, as its card prints them. Empty for one that has the hands or lacks none."""
    kept_stores: list[KeptStore]
    """Where it lacks none and no flag keeps it back: each store that the entries above need (SC23)."""
    held: Words | None
    """Why a flag keeps it back. Null: none does, or somebody is on it."""
    ready: bool
    """A trip of the player's own that has all it takes. It never leaves by itself: the row opens its card, which sends it."""
    all_day: bool
    """It is under way with the player's whole day: it is only read, and stays where it is while the others are moved."""
    left_s: int | None
    """Of a job laid a load at a time, while one lies there: how long until that one is done, and with it this entry's others when it is its own.
    It can still be taken out, and the load goes on."""
    starts_at: At | None
    """Of a second job in one stay over there: when the one that the player is out on is done, and this one starts. Null: it is no such job."""
    back_at: At | None
    """When they are home after it."""


class RunRow(Wire):
    kind: Literal["run"]
    card: Id
    name: Words
    done_work: HandSeconds
    work: HandSeconds
    """The whole of one round."""
    left_s: int | None
    """What one round, less what is done of it, would take, in seconds as of the view: never all of `times`. Null while the player can't work."""
    times: int
    """As on a tap's row."""
    before_rules: bool
    """As on a tap's row."""
    after_job: Thing | None
    """As on a tap's row."""
    lacks: list[Price]
    """As on a tap's row."""
    kept_stores: list[KeptStore]
    """As on a tap's row."""
    held: Words | None
    """As on a tap's row."""


class MixRow(Wire):
    kind: Literal["mix"]
    mix: Id
    name: Words
    until: Annotated[StoreReached | ShareReached | SkillReached, Field(discriminator="kind")]
    cant_start: bool
    """Nothing in it can run now: it keeps its place, and what is under it goes on."""
    job: Id | None
    """Of one that waits, its first job, whose reason the row gives. Null: it runs, or has none to give."""
    lacks: list[Price]
    """As on a tap's row, of that job."""
    held: Words | None
    """As on a tap's row, of that job."""


class MixGoal(Wire):
    """What a mix in the queue could be ended by."""

    until: Annotated[StoreReached | ShareReached | SkillReached, Field(discriminator="kind")]
    lands_at: At


class HoursRow(Wire):
    """The hours that an answer costs (SC81): it can't be moved or taken out, and it is never sent back."""

    kind: Literal["hours"]
    source: Id
    name: Words
    """The answer's button."""
    done_work: HandSeconds
    work: HandSeconds
    progress: Progress
    """The bar of all of it."""
    steps: int
    step_ends_at: At | None
    """When the step under way ends. Null: it waits."""


type QueueRow = Annotated[TapRow | RunRow | MixRow | HoursRow, Field(discriminator="kind")]
