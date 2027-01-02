"""The bill taken at its times (EN64). A line is paid whole or not at all, but for one that `lowers` a setting (bill/lowered.py). One that
can't be paid is passed over for the next, and nobody owes. What a line sets goes back to `game`, for the story to put."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

from ...design.cards import BillLine, Due, Sets
from ...design.conditions import Fact, Value
from ...design.effects import Effect
from ...design.ids import BeatId, BillId, StateId
from ...design.sets import applied
from ...engine.core.ids import StoreId
from ..again import comes_due
from ..cards import state_of
from ..changes import refilled, shift
from ..hands.claims import owe
from ..limits.floors import spare
from ..stages import finished
from ..state import Economy
from ..cardlife.piles import wanting
from ..stores import Town
from . import first_day, lowered
from .lines import unpaid
from .prices import ENDED, Price, cards_of, in_order, joined, price, question_of

ASKED, WAITS = "bill:asked:", "bill:waits:"
"""Tallies: a line whose card has started afresh and is looked at as its season ends; and one passed over while its question was on
screen."""


@dataclass(frozen=True)
class Billed:
    economy: Economy
    sets: tuple[Sets, ...] = ()
    """In the order the bill ran."""


@dataclass(frozen=True)
class Paid:
    """The player pays a line that stands unpaid. There is enough for all of it."""

    line: BillLine


def take(town: Town, due: Due) -> Billed:
    """Every line that pays at this time, one after another. Each reads the last one's sets."""
    if first_day.held(town.economy):
        return Billed(town.economy)
    sets: tuple[Sets, ...] = ()
    for line in in_order(town):
        question = question_of(town, line)
        if due not in line.pays:
            continue
        if cards_of(town, line):
            town = replace(town, economy=_asked(town, line))
        elif question is not None and town.facts.value((Fact.OPEN, str(question.id))):
            town = replace(town, economy=_noted(town.economy, WAITS + line.id, 1))
        else:
            town, put = _with(town, line, pay(town, line))
            sets = (*sets, *put)
    return Billed(town.economy, sets)


def pay(town: Town, line: BillLine) -> Billed:
    """One line now, if there is enough for all of it, or for what its setting can be lowered to."""
    for here, lowers in lowered.ways(town, line):
        cost = price(here, line)
        if not lacking(here, line, cost):
            economy = _taken(here, cost)
            return Billed(replace(economy, unpaid=economy.unpaid - {line.id}), tuple(sets for sets in (line.sets, lowers) if sets))
    return Billed(replace(town.economy, unpaid=town.economy.unpaid | {line.id}), (line.unpaid_sets,) if line.unpaid_sets else ())


def _taken(town: Town, cost: Price) -> Economy:
    town = replace(town, economy=paid_now(town, cost.stores))
    for effect in cost.hours:
        town = replace(town, economy=owe(town, effect))
    return town.economy


def paid_now(town: Town, stores: Mapping[StoreId, int]) -> Economy:
    for store, n in stores.items():
        town = replace(town, economy=shift(town, store, -n))
    return town.economy


def lacking(town: Town, line: BillLine, cost: Price) -> dict[StoreId, int]:
    """What there isn't enough of, and by how much. What an open build still wants comes before a line that is `after` it."""
    short: dict[StoreId, int] = {}
    for store, n in cost.stores.items():
        spoken_for = sum(wants for (card, of), wants in wanting(town).items() if of == store and card in line.after)
        if (by := n - max(0, spare(town, store) - spoken_for)) > 0:
            short[store] = by
    return short


def season_turned(town: Town, by: BeatId | None, afresh: Callable[[Town], Economy]) -> Billed:
    """What the old season's cards were left at, then the new season's cards by `afresh`, then the turn's bill."""
    left, sets = _left_undone(town)
    season = town.facts.value((Fact.STATE, "season"))
    sets = (*sets, *(marks for line in town.plan.catalogue.bill if season not in line.seasons and (marks := lowered.over(town, line))))
    town = _supposing(replace(town, economy=first_day.turned(left, town.plan.catalogue, by)), sets)
    town = replace(town, economy=refilled(town))
    town = replace(town, economy=afresh(town))
    got = take(replace(town, economy=first_day.begun(town) or town.economy), Due.TURN)
    return Billed(got.economy, (*sets, *got.sets))


def looked_in(town: Town) -> Billed:
    """As a visit begins, before its scenes: a bill that has waited since the turn is taken if this is its day 1."""
    economy = first_day.begun(town)
    return Billed(town.economy) if economy is None else take(replace(town, economy=economy), Due.TURN)


def unsettled(economy: Economy) -> bool:
    """Whether `settle` has a line to look at."""
    return bool(economy.unpaid) or any(name.startswith(WAITS) for name in economy.tallies)


def settle(town: Town) -> Billed:
    """At any instant: lines that are over, the end of the bill, and those whose question has gone from the screen unanswered."""
    waiting = tuple(line for line in town.plan.catalogue.bill if WAITS + line.id in town.economy.tallies)
    if town.facts.holds(ENDED):
        return _ended(town)
    over = frozenset(line.id for line in unpaid(town.economy.unpaid, town.plan.catalogue) if _over(town, line))
    economy = replace(town.economy, unpaid=town.economy.unpaid - over) if over else town.economy
    town, sets = replace(town, economy=economy), tuple[Sets, ...]()
    for line in waiting:
        question = question_of(town, line)
        if question is None or town.facts.value((Fact.OPEN, str(question.id))):
            continue
        town = replace(town, economy=_without(town.economy, WAITS + line.id))
        if line in in_order(town):
            town, put = _with(town, line, pay(town, line))
            sets = (*sets, *put)
    return Billed(town.economy, sets)


def answered(town: Town, effect: Effect) -> Economy:
    """An answer's cost has been paid, and is the payment of a line that waited for it."""
    economy = town.economy
    for line in town.plan.catalogue.bill if any(name.startswith(WAITS) for name in economy.tallies) else ():
        question = question_of(town, line)
        if question and any(e.id == effect.id for a in (*question.answers, *question.changes) for c in a.cost for e in c.value):
            economy = _without(replace(economy, unpaid=economy.unpaid - {line.id}), WAITS + line.id)
    return economy


def _with(town: Town, line: BillLine, got: Billed) -> tuple[Town, tuple[Sets, ...]]:
    return _supposing(replace(town, economy=got.economy), got.sets), got.sets


def _supposing(town: Town, sets: tuple[Sets, ...]) -> Town:
    """As the story will have it once it has put them."""
    for one in sets:
        def now(name: StateId, town: Town = town) -> Value:
            value = town.facts.value((Fact.STATE, name))
            assert not isinstance(value, frozenset)
            return value
        town = replace(town, facts=town.facts.supposing({(Fact.STATE, str(s)): v for s, v in applied(one, now).items()}))
    return town


def _asked(town: Town, line: BillLine) -> Economy:
    economy = _noted(town.economy, ASKED + line.id, 1)
    for card in cards_of(town, line):
        economy = replace(economy, cards={**economy.cards, card: comes_due(state_of(economy, card), town.plan.catalogue.cards[card])})
    return economy


def _left_undone(town: Town) -> tuple[Economy, tuple[Sets, ...]]:
    economy, sets = town.economy, tuple[Sets, ...]()
    for line in town.plan.catalogue.bill:
        if ASKED + line.id not in economy.tallies:
            continue
        economy = _without(economy, ASKED + line.id)
        if not _done(town, line) and joined(town, line):
            economy = replace(economy, unpaid=economy.unpaid | {line.id})
            sets = (*sets, *((line.unpaid_sets,) if line.unpaid_sets else ()))
    return economy, sets


def _done(town: Town, line: BillLine) -> bool:
    cards = town.plan.catalogue.cards
    return all(finished(state_of(town.economy, card), cards[card]) for card in cards_of(town, line))


def _over(town: Town, line: BillLine) -> bool:
    """Built again or answered again, or no longer on the bill. What takes itself off it by its own `unpaid` is over as that state is
    set again."""
    if line.leaves and _supposing(town, (line.unpaid_sets,)).facts.holds(line.leaves):
        return not town.facts.holds(line.leaves)
    return bool(cards_of(town, line)) and _done(town, line) or not joined(town, line)


def _ended(town: Town) -> Billed:
    """What `pay` would bring back counts as paid for good, and no hours of the bill's are still worked off."""
    economy, catalogue = town.economy, town.plan.catalogue
    paid = tuple(line for line in unpaid(economy.unpaid, catalogue) if line.back is Due.TURN)
    billed = {name for line in catalogue.bill for name in line.price} | {
        e.id for line in catalogue.bill if (q := question_of(town, line)) for a in (*q.answers, *q.changes) for c in a.cost for e in c.value}
    claims = tuple(c for c in economy.claims if c.done_at is not None or c.source not in billed)
    tallies = {name: n for name, n in economy.tallies.items() if not name.startswith((ASKED, WAITS))}
    if not paid and len(claims) == len(economy.claims) and len(tallies) == len(economy.tallies):
        return Billed(economy)
    names: frozenset[BillId] = economy.unpaid - {line.id for line in paid}
    return Billed(replace(economy, unpaid=names, claims=claims, tallies=tallies), tuple(line.sets for line in paid if line.sets))


def _noted(economy: Economy, name: str, n: int) -> Economy:
    return replace(economy, tallies={**economy.tallies, name: n})


def _without(economy: Economy, name: str) -> Economy:
    return replace(economy, tallies={k: v for k, v in economy.tallies.items() if k != name})
