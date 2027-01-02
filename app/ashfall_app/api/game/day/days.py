"""Mixes, rules, claims and the lists the player puts in order."""
from typing import Annotated, Literal

from pydantic import Field, model_validator

from ....economy.needs.rules_over import Gone
from ....economy.state import Me, Pick
from ....game.actions import OrderList
from ....game.work import DayKind
from ..base import Counted, Id, Rate, Share, Thing, Units, Wire, Words
from ..work import Block
from .waits import (AmountMark as AmountMark, AndWhen as AndWhen, Mark as Mark, NeedIs as NeedIs, OnStore as OnStore, Otherwise as Otherwise,
                    SeasonIs as SeasonIs, ShareMark as ShareMark, When as When)


class CardPart(Wire):
    kind: Literal["card"]
    card: Id
    share: Share
    name: Words | None = None
    """The card's, which may not be on screen. A part that is shown has it, if the game may say it yet; one that is sent has none."""
    finished: bool = False
    """Its job is done, or gone for good, and its share goes to the others. One that only waits isn't."""


class MixPart(Wire):
    kind: Literal["mix"]
    mix: Id
    share: Share


type Part = Annotated[CardPart | MixPart, Field(discriminator="kind")]


class Retired(Thing):
    """A job whose place another took, by what the player did."""

    heir: Thing


class Mix(Wire):
    """The shares add up to 10000 at most; the rest is idle."""

    mix: Id
    name: Words
    parts: list[Part]
    retired: Retired | None
    """A card in it that is over: the mix has stopped, and runs again once it is saved without it."""


class MixRule(Wire):
    """While `when` holds, `mix` runs. The first rule that holds and whose mix can run wins."""

    kind: Literal["mix"]
    when: When
    and_when: AndWhen | None = None
    """The rule holds while this does too, by its own two marks. Not the store, need or season of `when` again, and none beside otherwise."""
    mix: Id


class TapRule(Wire):
    """While `when` holds, the card is tapped each time it can start."""

    kind: Literal["tap"]
    when: When
    """A store's two marks, a need, or beside one of those a season. No other kind is taken."""
    and_when: AndWhen | None = None
    """As a MixRule's. Of two things one is a store or a need."""
    card: Id
    name: Words | None = None
    """The card's, which may not be on screen. Every rule that is shown has it; one that is sent has none."""

    @model_validator(mode="after")
    def _a_level_or_a_need(self) -> "TapRule":
        if isinstance(self.when, Otherwise) or not isinstance(self.when, OnStore | NeedIs) and not isinstance(self.and_when, OnStore | NeedIs):
            raise ValueError("a rule that taps holds by a store's level or a need")
        return self


type Rule = Annotated[MixRule | TapRule, Field(discriminator="kind")]


class RuleOver(Wire):
    """A rule that can never run again. It stays in its place until the player takes it out or changes it."""
    rule: int
    """Its position in `rules`, from 0."""
    over_by: Gone
    """What is gone: `rule_need_over`, `rule_store_over`, `rule_job_over`. Where it is more than one of them, the first in this order."""


class RuleNeed(Wire):
    """A need that a rule can wait on, whether it is felt now or not."""

    need: Id
    name: Words
    met_by: list[Thing]
    """The cards that meet it now and that a rule can tap. A rule on this need takes no other card."""


class TapEntry(Wire):
    kind: Literal["tap"]
    card: Id
    times: int = Field(ge=1)
    """How often it is still to be done, with the one under way: that one stays, whatever is sent."""
    before_rules: bool = False
    """As its row has it. It keeps the place, or leaves it by being left out, and none is put there by a list."""


class RunEntry(Wire):
    """A line of the mix, run `times` times. The game keeps what is done of a round."""

    kind: Literal["run"]
    card: Id
    times: int = Field(ge=1)
    """As a tap's."""
    before_rules: bool = False
    """As a tap's."""


class StoreUntil(Wire):
    kind: Literal["store"]
    store: Id
    level_units: Units


class ShareUntil(Wire):
    """The store holds that part of what it has room for."""

    kind: Literal["share"]
    store: Id
    share: Share


class SkillUntil(Wire):
    kind: Literal["skill"]
    skill: Id
    level: int


class MixEntry(Wire):
    """The mix runs until `until` holds."""

    kind: Literal["mix"]
    mix: Id
    until: Annotated[StoreUntil | ShareUntil | SkillUntil, Field(discriminator="kind")]


type Queued = Annotated[TapEntry | RunEntry | MixEntry, Field(discriminator="kind")]


class Waste(Counted):
    """A card in the running mix whose store is full."""

    card: Id
    wasted: Rate


class Claim(Wire):
    source: Id
    name: Words | None
    """Null: the sheets have no word for it."""
    share: Share
    fails: bool
    ends: bool
    """Hours owed, which are worked off. A standing claim has no end that the game knows."""


class JobPart(Wire):
    """A job that has a part of somebody's day."""

    card: Id
    share: Share


class LineWait(Wire):
    """A line that a store holds, with what it is short of."""

    card: Id
    blocked: Block


class Day(Wire):
    """One person's, crew's or town mix's row."""

    owner: Id
    name: Words
    kind: DayKind
    person_ids: list[Id]
    """The people in a crew of several or on a town mix, each in the view's `people`. Empty on any other day."""
    person: Id | None
    """On a crew of one named person: whose day it is, and `name` is theirs. Null: any other day."""
    active: Id | None
    """The mix the player chose."""
    own_mix: Id | None
    """The mix of their own that they were moved off for a town mix or a crew, while it exists."""
    running: Id | None
    """The mix that runs now, which a rule may have put over it."""
    job: Id | None
    """The card that has their hands before their mix does, whoever put them there. `rule_on` says which rule of theirs, if one did."""
    job_parts: list[JobPart]
    """On somebody else's day, the lines of it that aren't their mix's: jobs, and the work of a crew of several."""
    line_waits: list[LineWait]
    """On the day of a crew of several or a town mix, its lines that wait, in the mix or out of it. Empty on any other day."""
    claims: list[Claim]
    """On somebody else's day, the claims beside `job` or `job_parts`."""
    idle: Share | None
    """On a town mix with something set, the part of the day that is set and that no job set in it can take now. The part that isn't set is
    what the shares of its mix leave. Null: nothing is set, or nobody's day is its."""
    stands_idle: bool
    """Nothing can run in the mix that the player set, so whoever's day it is stands idle. False too for one that was emptied."""
    day_off: bool
    """Whoever's day it is has a day off: of a crew of several and a town mix, everybody in it."""
    cannot: list[Id] = []
    """While `stands_idle`: the jobs in the mix that runs that nobody whose day it is can do, whatever else holds them."""
    crew_has: Id | None
    """The crew of several that has them while their own mix gets no hours. It may have no row of its own."""
    mix_has: int | None
    """On somebody else's day, what the mix that runs has of it, in basis points: at 0 it is not on. Null: all of it, or no mix."""
    job_has: int | None
    """What `job` has of the day beside claims, in basis points. Null: no job, or no claims."""
    rules: list[Rule]
    rules_over: list[RuleOver] = []
    """Those of `rules` that can never run again, each with what is gone. They keep their places, and are neither `passed` nor `holding`."""
    passed: list[int]
    """The positions in `rules`, from 0, of those that hold and are passed over, because their mix can't run."""
    rule_on: int | None
    """The position in `rules`, from 0, of the one that sets what runs now. Null: none does."""
    holding: list[int]
    """The positions in `rules`, from 0, of those that hold now, whatever they run."""
    background_on: list[int] = []
    """The positions in `rules`, from 0, of those that hold and whose background job, which takes no hands, is running by them: `rule_on`
    is said of them too. One whose job can't start (its store is full, or what it takes is short) isn't among them."""
    and_waits: list[int]
    """The positions in `rules`, from 0, of those that wait for their `and_when` alone. Any other that doesn't hold waits for its `when`."""
    full: list[Waste]
    may_add: list[Id]
    """The crews' jobs that "Add job" may offer on this row: on a crew's, its own; on anybody else's, those of the player's crew, on
    top of every job whose card has `crews_job` false."""
    kept_out: list[Id] = []
    """The jobs in the saved mixes that are another crew's or person's: a mix that holds one, itself or through another mix, is refused on
    this row. Such a job may have no card in the view; its name is in the mix."""
    under_next: int | None = None
    """On the player's day, how many of `rules`, the last of them before otherwise, stand under Next's row. Null: the day has no such row."""


class Hands(Wire):
    free: int
    jobs: int
    """Jobs that need somebody."""


class DayBar(Wire):
    """Every claim on the player's day, in the order they are filled. Together they can be over the whole."""

    claims: list[Claim]
    hands: Hands | None
    """Null until the game shows it."""
    idle: Share
    """The part of the day that nothing takes."""
    empty: list[Id]
    """The cards of the running mix whose share neither they nor another job can take now."""


class PartyChoice(Wire):
    who: Pick
    twice: bool
    """Whoever went last time isn't picked."""
    me: Me


class OrderRows(Wire):
    """One list for set_order, in its order now."""

    which: OrderList
    things: list[Thing]
