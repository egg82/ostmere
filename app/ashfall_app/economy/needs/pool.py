"""The hours of work that the whole town has left in it (needs.jsonl, `worked`; format.md, "Standing cards"). Kept as a part of what the town
of now can have, so nobody who comes, leaves or is hurt changes how full it is."""
from collections.abc import Iterator, Mapping
from fractions import Fraction

from ...design.ids import PersonId
from ...design.parts.town_needs import Meets, TownNeed, WorkedOut
from ..cardlife.hurts import in_bed
from ..hands.people import Folk
from ..measures import At
from ..settling.spans import moved, reaches
from ..shares import NONE, WHOLE, Table
from ..stores import Town
from .town import LEFT, RESTED, has_left, worked_out


def pool_turns(at: At) -> Iterator[int | None]:
    """When it is gone, or all back, if every rate stays as it is."""
    for need, on in worked_out(at.town):
        rate, left = _rate(at, need, on), has_left(at.town, need)
        yield reaches(rate, at.town.economy.time, RESTED - left if rate > 0 else -left)


def rested_at(at: At, need: TownNeed, on: WorkedOut) -> int | None:
    """When all of it is back, if every rate stays as it is. None while none of it comes back."""
    return reaches(_rate(at, need, on), at.town.economy.time, RESTED - has_left(at.town, need))


def worked_on(at: At) -> set[str]:
    """The cards whose hands fill or empty it."""
    return {str(card) for who in _counted(at.town) for card in at.table.each.get(who, {})}


def pool_at(at: At, tallies: Mapping[str, int], to: int) -> dict[str, int]:
    """`tallies` with what is left at `to`, and nothing where that is all of it."""
    out = dict(tallies)
    for need, on in worked_out(at.town):
        left = has_left(at.town, need) + moved(_rate(at, need, on), at.town.economy.time, to)
        out[LEFT + need.id] = min(RESTED, max(0, left))
        if left >= RESTED:
            del out[LEFT + need.id]
    return out


def _counted(town: Town) -> tuple[PersonId, ...]:
    folk = Folk(town)
    off = {*folk.away, *in_bed(town), *(hurt.person for hurt in town.economy.hurts)}
    return tuple(who for who in folk.here if who not in off)


def _rate(at: At, need: TownNeed, on: WorkedOut) -> Fraction:
    """The part of it that comes back in an hour, below 0 for what is worked. An hour that gives some back is none of work. It is of time:
    somebody slow or good at a card tires no less or more by an hour of it."""
    town, table, there, by = at.town, at.table, _counted(at.town), NONE
    for worker in at.workers:   # hours that are owed on no card
        by -= sum((part.of_day for part in worker.claims if part.card is None), NONE) * sum((n for who, n in worker.people if who in there), NONE)
    paces = {(who, card): pace for worker in at.workers for who, _ in worker.people for card, pace in worker.paces.items()}
    for who in there:
        for card, hands in table.each.get(who, {}).items():
            work = town.plan.catalogue.cards[card].standing
            meets = work.meets if work and work.meets and work.meets.need == need.id else None
            hours = hands / paces.get((who, card), WHOLE)
            by += hours * _gives(town, table, meets) if meets else -hours
    return by / (on.hours * len(there)) if there else NONE


def _gives(town: Town, table: Table, meets: Meets) -> Fraction:
    burn = {line.source for line in table.lines if line.want < 0 and line.gets}
    return next((g.hours for g in meets.gives if town.facts.holds(g.when) and (not g.lit or burn.intersection(g.lit))), NONE)
