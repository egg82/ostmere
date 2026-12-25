"""Mixes, rules, claims and the lists the player puts in order."""
from typing import Annotated, Literal

from pydantic import Field, model_validator

from ....economy.state import Me, Pick
from ....game.actions import OrderList
from ..base import At, Counted, HandSeconds, Id, Rate, Share, Thing, Units, Wire, Words
from .waits import (AmountMark as AmountMark, AndWhen as AndWhen, Mark as Mark, NeedIs as NeedIs, OnStore as OnStore, Otherwise as Otherwise,
                    SeasonIs as SeasonIs, ShareMark as ShareMark, When as When)


class CardPart(Wire):
    kind: Literal["card"]
    card: Id
    share: Share
    name: Words | None = None
    """The card's, which may not be on screen. A part that is shown has it, if the game may say it yet; one that is sent has none."""
    finished: bool = False
    """Its job is done, or gone for good with nothing to stand in for it. One that only waits isn't."""


class MixPart(Wire):
    kind: Literal["mix"]
    mix: Id
    share: Share


type Part = Annotated[CardPart | MixPart, Field(discriminator="kind")]


class Mix(Wire):
    """The shares add up to 10000 at most; the rest is idle."""

    mix: Id
    name: Words
    parts: list[Part]
    retired: Thing | None
    """A card in it that is gone: the mix is greyed and names it."""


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
    """As a MixRule's. Of two things one is a store or a need, and the card meets each need among them."""
    card: Id
    name: Words | None = None
    """The card's, which may not be on screen. Every rule that is shown has it; one that is sent has none."""

    @model_validator(mode="after")
    def _a_level_or_a_need(self) -> "TapRule":
        if isinstance(self.when, Otherwise) or not isinstance(self.when, OnStore | NeedIs) and not isinstance(self.and_when, OnStore | NeedIs):
            raise ValueError("a rule that taps holds by a store's level or a need")
        return self


type Rule = Annotated[MixRule | TapRule, Field(discriminator="kind")]


class RuleNeed(Wire):
    """A need that a rule can wait on, whether it is felt now or not."""

    need: Id
    name: Words
    met_by: list[Thing]
    """The cards that meet it now and that a rule can tap. A rule on this need takes no other card."""


class TapEntry(Wire):
    kind: Literal["tap"]
    card: Id
    until_stages: int
    """Stages of the card done in all."""


class RunEntry(Wire):
    """A line of the mix, run once. The game keeps the count of what is done."""

    kind: Literal["run"]
    card: Id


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


class TapRow(Wire):
    kind: Literal["tap"]
    card: Id
    name: Words
    until_stages: int
    """Stages of the card done in all."""


class RunRow(Wire):
    kind: Literal["run"]
    card: Id
    name: Words
    done_work: HandSeconds
    work: HandSeconds
    """The whole of the run."""


class MixRow(Wire):
    kind: Literal["mix"]
    mix: Id
    name: Words
    until: Annotated[StoreReached | ShareReached | SkillReached, Field(discriminator="kind")]


class MixGoal(Wire):
    """What a mix in the queue could be ended by."""

    until: Annotated[StoreReached | ShareReached | SkillReached, Field(discriminator="kind")]
    lands_at: At


type QueueRow = Annotated[TapRow | RunRow | MixRow, Field(discriminator="kind")]


class Waste(Counted):
    """A card in the running mix whose store is full."""

    card: Id
    wasted: Rate


class Day(Wire):
    """One person's or crew's row."""

    owner: Id
    name: Words
    is_crew: bool
    active: Id | None
    """The mix the player chose."""
    running: Id | None
    """The mix that runs now, which a rule may have put over it."""
    job: Id | None
    """The card that their own hands are on, whoever put them there. `rule_on` says which rule, if one did."""
    rules: list[Rule]
    passed: list[int]
    """The positions in `rules`, from 0, of those that hold and are passed over, because their mix can't run."""
    rule_on: int | None
    """The position in `rules`, from 0, of the one that sets what runs now. Null: none does."""
    holding: list[int]
    """The positions in `rules`, from 0, of those that hold now, whatever they run."""
    and_waits: list[int]
    """The positions in `rules`, from 0, of those that wait for their `and_when` alone. Any other that doesn't hold waits for its `when`."""
    full: list[Waste]
    doing: Words | None
    """Not null while the pot is dry and they are getting food: said in place of what they usually do."""


class Claim(Wire):
    source: Id
    name: Words | None
    """Null: the sheets have no word for it."""
    share: Share
    fails: bool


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
    only_card: Thing | None
    """Null: every job with one place."""


class OrderRows(Wire):
    """One list for set_order, in its order now."""

    which: OrderList
    things: list[Thing]
