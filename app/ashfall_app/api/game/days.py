"""Mixes, rules, claims and the lists the player puts in order."""
from enum import Enum
from typing import Annotated, Literal

from pydantic import Field

from ...game.actions import OrderList
from .base import Amount, HandSeconds, Id, Rate, Share, Thing, Wire, Words


class CardPart(Wire):
    kind: Literal["card"]
    card: Id
    share: Share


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


class Watched(Enum):
    STORE = "store"
    SKILL = "skill"
    CARD = "card"


class Turn(Enum):
    AT_LEAST = "at_least"
    AT_MOST = "at_most"


class Test(Wire):
    """The player's own condition. It starts at `on_level` and stops at `off_level`."""

    watched: Watched
    id: Id
    turn: Turn
    on_level: int
    """Engine units for a store, a level for a skill, times done for a card; basis points of the cap where `on_of_cap` or `off_of_cap` says so."""
    off_level: int
    on_of_cap: bool
    off_of_cap: bool


class Rule(Wire):
    """While `when` holds and no `unless` does, `mix` runs. The first rule that is on wins."""

    when: Test
    unless: list[Test]
    mix: Id


class Waste(Wire):
    """A card in the running mix whose store is full."""

    card: Id
    store: Id
    name: Words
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
    rules: list[Rule]
    full: list[Waste]


class Claim(Wire):
    source: Id
    name: Words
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


class PartyChoice(Wire):
    choice: Id
    only_card: Thing | None
    """Null: every job with one place."""


class OrderRows(Wire):
    """One list for set_order, in its order now."""

    which: OrderList
    things: list[Thing]


class Bill(Wire):
    line: Id
    name: Words
    costs: list[Amount]
    work: HandSeconds
    unpaid: bool
    """It can be paid on any day."""
