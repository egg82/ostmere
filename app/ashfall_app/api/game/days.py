"""Mixes, rules, claims and the lists the player puts in order."""
from typing import Annotated, Literal

from pydantic import Field

from ...game.actions import OrderList
from .base import Amount, HandSeconds, Id, Rate, Share, Thing, Units, Wire, Words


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


class StoreLevel(Wire):
    """Holds once the store is over, or under, `level_units`, and goes on holding until it is back at `until_units`."""

    kind: Literal["store"]
    store: Id
    over: bool
    level_units: Units
    until_units: Units


class SeasonIs(Wire):
    kind: Literal["season"]
    season_id: Id


class Otherwise(Wire):
    """Always holds."""

    kind: Literal["otherwise"]


type When = Annotated[StoreLevel | SeasonIs | Otherwise, Field(discriminator="kind")]


class Rule(Wire):
    """While `when` holds, `mix` runs. The first rule that holds and whose mix can run wins."""

    when: When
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
    passed: list[int]
    """The positions in `rules`, from 0, of those that hold and are passed over, because their mix can't run."""
    full: list[Waste]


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
