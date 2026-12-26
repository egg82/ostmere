"""The jobs on somebody's day, read off the hours that the economy gives them: one that leaves their mix nothing, claims not counted,
goes before it (810), and the others are lines of the day. In a crew of several the crew's lines are lines of it too (811)."""
import math
from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass
from fractions import Fraction

from ...design.ids import CrewId, PersonId
from ...engine.core.ids import CardId
from ..hands.bar import Claimed, bar_of
from ..hands.people import Folk
from ..shares import NONE, WHOLE, Table, Worker
from ..stores import Town
from .parties import busy_with

ALL = 10_000
"""A whole day, in basis points."""


@dataclass(frozen=True)
class Jobs:
    whole: CardId | None = None
    """One that they are out on, or that ends and has every hour that claims leave."""
    parts: tuple[tuple[CardId, Fraction], ...] = ()
    """The lines of the day that aren't their mix's, each with its part of the day."""
    claims: tuple[Claimed, ...] = ()
    """Those on the day beside `whole` or `parts`."""
    crew: CrewId | None = None
    """The crew of several whose work has them, while their own mix gets no hours."""


def jobs_of(town: Town, workers: tuple[Worker, ...], table: Table, who: PersonId, mix: Mapping[CardId, Fraction]) -> Jobs:
    """For anybody but the player, whose own is `Day.tap`. `mix` has the shares of the mix that is on for them."""
    bar = bar_of(town, workers, table, who)
    if bar is None:
        return Jobs()
    cards = town.plan.catalogue.cards
    out = busy_with(town.economy, town.plan.catalogue, who)
    on = tuple((card, n) for card, n in bar.lines.items() if n)
    crew, work = _crews_work(town, who, {card for card, _ in on}) 
    if any(card in mix and card not in work for card, _ in on):
        crew = None
    claims = tuple(c for c in bar.claims if c.gets)
    claimed = sum((c.gets for c in claims), NONE)
    for card, n in on:
        if not cards[card].standing and n + claimed == WHOLE and (card == out or cards[card].stages is not None):
            return Jobs(card, (), claims, crew)
    parts = tuple((card, n) for card, n in on if card in work or not cards[card].standing and card not in mix)
    return Jobs(None, parts, claims, crew)


@dataclass(frozen=True)
class Said:
    """A day's parts as the page says them: basis points in whole percents, which with the rest come to the whole (814)."""
    parts: tuple[tuple[CardId, int], ...]
    claims: tuple[tuple[Claimed, int], ...]
    mix: int | None
    """What their mix has of the day. None: all of it, or they have no mix on."""


def said(got: Jobs, mix: bool) -> Said:
    """The mix that is on has what the lines and claims leave, and nothing while a crew or a job has them."""
    of = [n for _, n in got.parts] + [c.gets for c in got.claims]
    *each, rest = _percents((*of, WHOLE - sum(of, NONE)))
    parts = tuple((card, n) for (card, _), n in zip(got.parts, each))
    claims = tuple(zip(got.claims, each[len(parts):]))
    theirs = 0 if got.crew is not None or got.whole is not None else rest
    return Said(parts, claims, theirs if mix and theirs < ALL else None)


def _percents(of: Sequence[Fraction]) -> list[int]:
    """Of parts that come to the whole: the largest remainders get what rounding down leaves, and no part is rounded to nothing."""
    out = [math.floor(n * 100) for n in of]
    for i in sorted(range(len(of)), key=lambda i: out[i] - of[i] * 100)[:100 - sum(out)]:
        out[i] += 1
    for i, n in enumerate(of):
        if n and not out[i]:
            out[out.index(max(out))] -= 1
            out[i] = 1
    return [n * 100 for n in out]


def _crews_work(town: Town, who: PersonId, on: Set[CardId]) -> tuple[CrewId | None, frozenset[CardId]]:
    """Their crew of several and those of its work that they have hours on: none of either without such a card."""
    folk = Folk(town)
    crew = folk.crew_of.get(who)
    if crew is None or crew in folk.sole:
        return None, frozenset()
    work = frozenset(card for plan in folk.work_of(crew) for card in plan if card in on)
    return (crew if work else None), work
