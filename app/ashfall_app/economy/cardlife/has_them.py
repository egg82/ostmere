"""The jobs on somebody's day, read off the hours that the economy gives them: one that leaves their mix nothing, claims not counted,
goes before it (810), and the others are lines of the day. In a crew of several the crew's lines are lines of it too (811)."""
import math
from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass
from fractions import Fraction

from ...design.cards import ByParty
from ...design.effects import CrewTarget
from ...design.ids import CrewId, PersonId
from ...engine.core.ids import CardId
from ..hands.bar import Claimed, bar_of
from ..hands.mixes import runs
from ..hands.people import folk_of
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
    """For anybody but the player, whose own is `Day.tap`. `mix` has the shares of the mix that is on for them: with none there, every line
    of their day is one that the sheets give them (818)."""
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
    parts = tuple((card, n) for card, n in on if card in work or card not in mix and (not mix or not cards[card].standing))
    return Jobs(None, parts, claims, crew)


@dataclass(frozen=True)
class Said:
    """A day's parts as the page says them: basis points in whole percents, which with the rest come to the whole (814)."""
    parts: tuple[tuple[CardId, int], ...]
    claims: tuple[tuple[Claimed, int], ...]
    mix: int | None
    """What their mix has of the day. None: all of it, or they have no mix on."""
    job: int | None
    """What the job that has them has of the day. None: no job has them, or no claims stand beside it."""


def said(got: Jobs, mix: bool) -> Said:
    """The mix that is on has what the lines and claims leave, and nothing while a crew or a job has them."""
    of = [n for _, n in got.parts] + [c.gets for c in got.claims]
    *each, rest = _percents((*of, WHOLE - sum(of, NONE)))
    parts = tuple((card, n) for (card, _), n in zip(got.parts, each))
    claims = tuple(zip(got.claims, each[len(parts):]))
    theirs = 0 if got.crew is not None or got.whole is not None else rest
    return Said(parts, claims, theirs if mix and theirs < ALL else None, rest if got.whole is not None and claims else None)


def crews_days(town: Town) -> Mapping[CrewId, Jobs]:
    """Each crew of several that has a job or a line, in the order of the catalogue (818): the job that has all of it, or the lines that
    it works where no mix of its own names them. One that everybody has left keeps its row, with neither."""
    folk = folk_of(town)
    out_on = {who.crew: card.id for card in (town.plan.catalogue.cards[c] for c in folk.away.values())
              if not isinstance(card.doer, ByParty) and isinstance(who := card.doer.crew, CrewTarget)}
    working, out = set(folk.crew_of.values()), dict[CrewId, Jobs]()
    for crew in (c for c in folk.records if c not in folk.sole):
        if crew in out_on:
            out[crew] = Jobs(out_on[crew])
        elif crew in working and folk.for_crew.get(crew):
            now, plan = runs(town, crew), next(iter(folk.work_of(crew)), dict[CardId, Fraction]())
            out[crew] = Jobs(None, () if now.mix or now.card else tuple((card, n) for card, n in plan.items() if n))
        elif crew in folk.emptied:
            out[crew] = Jobs()
    return out


def work_at(town: Town, crew: CrewId) -> tuple[tuple[PersonId, ...], frozenset[CardId]]:
    """Those whose crew it is, and the cards of its work."""
    folk = folk_of(town)
    return tuple(who for who, at in folk.crew_of.items() if at == crew), frozenset(card for plan in folk.work_of(crew) for card in plan)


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
    folk = folk_of(town)
    crew = folk.crew_of.get(who)
    if crew is None or crew in folk.sole or crew not in folk.records:
        return None, frozenset()
    work = frozenset(card for plan in folk.work_of(crew) for card in plan if card in on)
    return (crew if work else None), work
