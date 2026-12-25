"""Which entry of the queue controls: whose card is tapped or line run next, and whose `until` is watched. A tap or a run that nothing
will make ready at the rates of now is passed over and keeps its place."""
from fractions import Fraction

from ...design.cards import Card
from ...design.conditions import Atom, Condition, Fact, Join, Op
from ...design.ids import StateId
from ...design.parts.levels import Level, Measures
from ...engine.core.ids import CardId, SkillId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..cards import Wait, asks, goes_now, is_open, state_of, waits
from ..limits.floors import floor, spare
from ..limits.rooms import has_room
from ..shares import NONE, Table
from ..skills.learning import rising
from ..skills.tops import NEW, reach
from ..stages import under_way
from ..state import Queued, QueuedMix, QueuedRun, QueuedTap
from ..stores import Town, cap
from .by_share import by_share
from .line_runs import needs_of, rest_of


def controlling(town: Town, table: Table) -> Queued | None:
    """The first, or past stuck ones the first tap or run that isn't stuck. A mix never overtakes, and nothing overtakes a mix."""
    queue = town.economy.orders.queue
    ahead = next((entry for entry in queue if isinstance(entry, QueuedMix) or not _stuck(town, table, entry)), None)
    return next(iter(queue), None) if ahead is None or isinstance(ahead, QueuedMix) else ahead


def _stuck(town: Town, table: Table, entry: QueuedTap | QueuedRun) -> bool:
    card = town.plan.catalogue.cards[entry.card]
    if isinstance(entry, QueuedRun):
        return _run_stuck(town, table, card, entry)
    state = state_of(town.economy, card.id)
    if state.stage >= entry.until or under_way(state):
        return False
    if not is_open(town, card):
        return not _opens(town, table, card)
    return any(_stays(town, table, card, why) for why in waits(town, card))


def _opens(town: Town, table: Table, card: Card) -> bool:
    return not town.facts.holds(card.when) and _comes(town, table, card.when)


def _run_stuck(town: Town, table: Table, card: Card, entry: QueuedRun) -> bool:
    needs = needs_of(town, rest_of(town.economy, entry.card))
    if needs is None:
        return not _opens(town, table, card)
    if not has_room(town, card):
        return True
    paused = {pause.store for pause in town.economy.pauses}
    return any(not _fills(town, table, store, n) for store, n in needs.items() if store in paused or spare(town, store) < n)


def _stays(town: Town, table: Table, card: Card, why: Wait) -> bool:
    """Whether that wait has no end in sight. Whoever is to be sent, and what a card is set to, are the player's to change."""
    match why:
        case Wait.NEEDS:
            return not _comes(town, table, card.needs[state_of(town.economy, card.id).stage + 1])
        case Wait.PILE:
            return _pile_stays(town, table, card)
        case Wait.PARTY | Wait.NOTHING:
            return True
        case Wait.LIGHT | Wait.HEAT | Wait.TAP | Wait.DAY:
            return False


def _pile_stays(town: Town, table: Table, card: Card) -> bool:
    pile = state_of(town.economy, card.id).pile
    short = {store: left for store, n in asks(town, card, goes_now(town, card)).items() if (left := n - pile.get(store, 0)) > spare(town, store)}
    return any(not _fills(town, table, store, left, table.piles.get((card.id, store), NONE)) for store, left in short.items())


def _fills(town: Town, table: Table, store: StoreId, n: int, piled: Fraction = NONE) -> bool:
    """The store comes to spare `n`. What goes from it into the card's own pile is no loss."""
    return table.rates.get(store, NONE) + piled > 0 and (piled > 0 or n + floor(town, store) <= cap(town, store))


def _comes(town: Town, table: Table, when: Condition) -> bool:
    """It holds, or what moves now will make it hold. Of what only an event changes nothing is known."""
    if town.facts.holds(when):
        return True
    if isinstance(when, Join):
        return (all if when.every else any)(_comes(town, table, part) for part in when.parts)
    if not isinstance(when, Atom):
        return False
    if when.fact is Fact.STATE and when.op is Op.TRUE:
        level = town.plan.catalogue.levels.get(StateId(when.name))
        return level is not None and _nears(town, table, level)
    if when.fact in (Fact.DONE, Fact.STAGE):
        return _counts_up(town, table, when)
    return False


def _nears(town: Town, table: Table, level: Level) -> bool:
    match level.measures:
        case Measures.STORE | Measures.NEED:
            store = StoreId(level.of)
            rate = table.rates.get(store, NONE)
            return rate < 0 if level.at_most else rate > 0 and level.level * QUANTITY_SCALE <= cap(town, store)
        case Measures.SKILL | Measures.PRACTICE:
            skill = SkillId(level.of)
            within = level.measures is Measures.PRACTICE or level.level <= reach(town.economy.skills.get(skill, NEW), town.plan.catalogue.effects).top
            return not level.at_most and within and rising(town, table.each)[1].get(skill, NONE) > 0
        case Measures.RUNNING | Measures.RULES:
            return False


def _counts_up(town: Town, table: Table, when: Atom) -> bool:
    """The card is being worked, and the stage it is at is the one, or its share goes on to the next."""
    card = town.plan.catalogue.cards[CardId(when.name)]
    state = state_of(town.economy, card.id)
    if not under_way(state) or not (state.ends is not None or table.hands.get(card.id, NONE) > 0):
        return False
    if when.fact is Fact.DONE:
        return card.stages is not None and state.stage + 1 >= card.stages
    return when.op is Op.AT_LEAST and isinstance(when.against, int) and (state.stage + 1 >= when.against or by_share(town, card))
