"""The bar of somebody's day (EN53): what the claims take, what each line of their plans gets, and what is left idle. It is read off the
table that the stores are worked out from, and is never worked out again. Every part is a part of the day, and they come to the whole."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.ids import PLAYER, EffectId, PersonId
from ...engine.core.ids import CardId
from ..cardlife.hurts import in_bed
from ..cardlife.parties import busy_with
from ..cards import all_day
from ..shares import NONE, WHOLE, Table, Worker
from ..stores import Town
from .mixes import runs, saved_shares, set_by_player, shares_of
from .pace import fit
from .people import folk_of
from ..placing import turns
from ..placing.on_crew import in_town

LEAST_IDLE = Fraction(1, 100)
"""Less than this of the day isn't said to be idle."""


@dataclass(frozen=True)
class Claimed:
    source: EffectId
    gets: Fraction
    """Less than it asks where it is short, or where a store holds back the card it is worked on."""
    short: Fraction
    """What the day has no room for. None is ever counted for hours that are worked off: they run on into the next day."""
    card: CardId | None
    """The card it is worked on, whose line in the bar is only what comes on top."""
    owed: int | None
    """Its place in Economy.claims, for hours that are worked off."""


@dataclass(frozen=True)
class DayBar:
    claims: tuple[Claimed, ...]
    """In the order they are filled."""
    lines: Mapping[CardId, Fraction]
    """Every line of their plans, in order, and nothing for one that gets nothing now."""
    idle: Fraction

    @property
    def fails(self) -> tuple[Claimed, ...]:
        """The claims that are short, the first to fail first."""
        return tuple(c for c in reversed(self.claims) if c.short)


def bar_of(town: Town, workers: tuple[Worker, ...], table: Table, who: PersonId) -> DayBar | None:
    """None for somebody who has no day to spend: they aren't in town, or can't work. Whoever is out on a job, or has the whole day on one
    stage, has that as the only line."""
    if away := (all_day(town)[:1] if who == PLAYER else ()) or _out(town, who):
        return DayBar((), {away[0]: WHOLE}, NONE)
    if who not in in_town(town) or not (able := fit(town, who)):
        return None
    on = [(worker, n) for worker in workers for p, n in worker.people if p == who]
    able = sum((n for _, n in on), NONE) or able
    pace = {c: by for worker, _ in on for c, by in worker.paces.items()}
    lines = dict.fromkeys((c for worker, _ in on for plan in worker.plans for c in plan), NONE) | {c: n / pace.get(c, WHOLE) / able for c, n in table.each.get(who, {}).items()}
    claims = list[Claimed]()
    for part in (replace(part, of_day=part.of_day * n / able) for worker, n in on for part in worker.claims):
        gets = part.of_day if part.card is None else min(part.of_day, lines.get(part.card, NONE))
        if part.card is not None:
            lines[part.card] = lines.get(part.card, NONE) - gets
        claims.append(Claimed(part.source, gets, part.short, part.card, part.owed))
    return DayBar(tuple(claims), lines, WHOLE - sum((c.gets for c in claims), NONE) - sum(lines.values(), NONE))


def unfilled(town: Town, of: DayBar) -> tuple[CardId, ...]:
    """The cards of the player's running mix that get nothing while more of the day is idle than the mix itself leaves (SC43)."""
    mix, on = shares_of(town, runs(town, PLAYER).mix), dict[CardId | None, Fraction]()
    for claim in of.claims:
        on[claim.card] = on.get(claim.card, NONE) + claim.gets
    asked = sum(on.values(), NONE) + sum((max(NONE, n - on.get(card, NONE)) for card, n in mix.items()), NONE)
    if of.idle - max(NONE, WHOLE - asked) < LEAST_IDLE:
        return ()
    return tuple(card for card, n in mix.items() if n and not of.lines.get(card) and not on.get(card))


def _out(town: Town, who: PersonId) -> tuple[CardId, ...]:
    card = busy_with(town.economy, town.plan.catalogue, who)
    return () if card is None else (card,)


def is_full(workers: tuple[Worker, ...]) -> bool:
    """A claim on the player's day has no room left in it."""
    return any(part.short for w in workers if any(p == PLAYER for p, _ in w.people) for part in w.claims)


def day_off(town: Town) -> frozenset[PersonId]:
    """Whom the page says a day off of (SC72): of those resting, whoever is neither laid up nor out on a job, which it says instead."""
    return frozenset(who for who in turns.resting(town) - frozenset(in_bed(town))
                     if busy_with(town.economy, town.plan.catalogue, who) is None)


def stands_idle(town: Town, workers: tuple[Worker, ...], table: Table, who: PersonId) -> bool:
    """A mix that the player set for them, or for their crew, has jobs, and nothing on their day can run (SC72). It is read off the hours that
    the table gives, so a store at its edge holds it as it holds its makers (Economy.parted)."""
    crew = None if who == PLAYER else folk_of(town).crew_of.get(who)
    can = folk_of(town).can(who, crew)
    if who in turns.resting(town) or not any(whose and set_by_player(town, whose, can) and (saved_shares(town, (now := runs(town, whose, can)).mix) or now.card and whose != PLAYER) for whose in (who, crew)):
        return False
    of = bar_of(town, workers, table, who)
    return of is not None and of.idle >= LEAST_IDLE and not any(of.lines.values())


def nothing_to_do(town: Town, workers: tuple[Worker, ...], table: Table) -> bool:
    """The player is in town and can work, and neither a tap, Next, a rule nor any mix gives their hands anything that can run."""
    of = bar_of(town, workers, table, PLAYER)
    return of is not None and of.idle >= LEAST_IDLE and not any(of.lines.values())
