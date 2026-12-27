"""Which lines the bill has now, in the order it takes them, and what each costs as things are."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.cards import BillLine, Due
from ...design.conditions import Atom, Condition, Fact, Name, Op, Value
from ...design.effects import Effect, Measured, On, StoreTarget
from ...design.evaluate import first
from ...design.facts import KeptFacts
from ...design.ids import BillId, EffectId, StateId
from ...design.records import Question
from ...design.sets import applied
from ...engine.core.ids import CardId, OfferId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..cards import state_of
from ..hands.hours import HAND_HOURS, cost_in_hours
from ..shares import NONE
from ..stages import finished
from ..stores import Town, acts, amounts
from .first_day import held
from .lines import unpaid

ENDED: Condition = Atom(Fact.STATE, "o_go_on", Op.TRUE)
"""Nothing falls due from here on (format.md, "Crews and the season's bill")."""
IN_HOURS: Mapping[str, int] = {"hand_hours": 1, "people_days": 24}
"""A person's day is 24 hand-hours (the same). `crew_days` go with the counts of iv-6, which nothing works out yet."""


@dataclass(frozen=True)
class Price:
    stores: Mapping[StoreId, int]
    """In engine units, above 0."""
    hours: tuple[Effect, ...]
    """Each a rate in hand-hours, to be worked off."""


def as_paid(town: Town) -> KeptFacts:
    """A card that an unpaid line has turned off is done all the same for the bill, which would lose the line with it."""
    told: dict[Name, Value | frozenset[str]] = {}
    for line in unpaid(town.economy.unpaid, town.plan.catalogue):
        for card in (town.plan.catalogue.cards.get(CardId(name)) for name in line.off):
            if card is not None:
                state = state_of(town.economy, card.id)
                told |= {(Fact.BEGUN, str(card.id)): state.begun, (Fact.DONE, str(card.id)): finished(state, card),
                         (Fact.STAGE, str(card.id)): state.stage}
    return town.facts.supposing(told) if told else town.facts


def joined(town: Town, line: BillLine) -> bool:
    """Whatever the season."""
    facts = as_paid(town)
    return facts.holds(line.joins) and not (line.leaves and facts.holds(line.leaves))


def in_order(town: Town) -> tuple[BillLine, ...]:
    """The bill's lines this season. Those that the player has put in order come first, by their list."""
    if town.facts.holds(ENDED):
        return ()
    season = town.facts.value((Fact.STATE, "season"))
    return tuple(line for line in _lines(town) if season in line.seasons and joined(town, line))


def on_list(town: Town) -> tuple[BillLine, ...]:
    """What the player sees and puts in order: this season's lines, and those of another that can still be paid by hand. Nothing before the
    season's bill begins."""
    if town.facts.holds(ENDED) or held(town.economy):
        return ()
    now = in_order(town)
    return tuple(line for line in _lines(town) if line in now or by_hand(town, line) and joined(town, line))


def by_hand(town: Town, line: BillLine) -> bool:
    """It stands unpaid, and `back` lets it be paid on any day."""
    return line.id in town.economy.unpaid and line.back is Due.TURN


def reordered(town: Town, given: tuple[BillLine, ...]) -> tuple[BillId, ...]:
    """The whole bill, with the lines on the list in the places they had between them, as `given` has them. The others don't move."""
    now, new = on_list(town), iter(given)
    return tuple((next(new) if line in now else line).id for line in _lines(town))


def _lines(town: Town) -> list[BillLine]:
    listed = town.economy.orders.bill
    return sorted(town.plan.catalogue.bill, key=lambda b: (listed.index(b.id) if b.id in listed else len(listed), b.order))


def cards_of(town: Town, line: BillLine) -> tuple[CardId, ...]:
    """A line that is a card takes nothing: the card is the payment."""
    return tuple(CardId(name) for name in line.price if name in town.plan.catalogue.cards)


def question_of(town: Town, line: BillLine) -> Question | None:
    asked = town.plan.catalogue.questions
    return next((asked[OfferId(name)] for name in line.price if name in asked), None)


def price(town: Town, line: BillLine) -> Price:
    facts, question = as_paid(town), question_of(town, line)
    if question is not None:
        return _answer(town, line, question)
    town = replace(town, facts=facts)
    stores, hours = dict[StoreId, int](), list[Effect]()
    for effect in (e for name in line.price if (e := town.plan.catalogue.effects.get(EffectId(name))) and acts(town, e)):
        if not counted(effect):
            continue
        if effect.on is On.HOURS or StoreTarget(HAND_HOURS) in effect.reaches or effect.unit in IN_HOURS:
            assert isinstance(effect.amount, Fraction) and effect.unit is not None
            hours.append(replace(effect, unit="hand_hours", amount=effect.amount * IN_HOURS[effect.unit]))
            continue
        # A line that sets something lays one thing again, and its rate's `each` counts every such thing there is.
        _add(stores, amounts(town, replace(effect, each=()) if line.sets else effect))
    return Price(stores, tuple(hours))


def counted(effect: Effect) -> bool:
    """False: it goes by a count, or by a part of what each section holds, that nothing works out yet."""
    return effect.unit in (None, *IN_HOURS) and not any(isinstance(t, Measured) for t in effect.each)


def _answer(town: Town, line: BillLine, question: Question) -> Price:
    """What the answer that would set the line's state to what it is now costs, and not what moving a guard over does. Another line's guard
    counts only if it comes earlier."""
    state, lines = StateId(line.id), in_order(town)
    later = lines[lines.index(line) + 1:] if line in lines else ()
    told: dict[Name, Value | frozenset[str]] = {
        (Fact.STATE, str(name)): value for other in later if question_of(town, other)
        for name, value in applied(other.unpaid_sets, lambda _: None).items()}
    facts, now = town.facts.supposing(told), town.facts.value((Fact.STATE, state))
    asked = replace(town, facts=facts)
    stores, hours = dict[StoreId, int](), list[Effect]()
    for answer in question.answers:
        if applied(answer.sets, lambda _: None).get(state) != now:
            continue
        for effect in first(answer.cost, facts.holds) or ():
            if cost_in_hours(effect):
                hours.append(effect)
            else:
                _add(stores, amounts(asked, effect))
        break
    return Price(stores, tuple(hours))


def _add(stores: dict[StoreId, int], came: tuple[tuple[StoreId, Fraction], ...]) -> None:
    for store, n in came:
        if n < 0:
            stores[store] = stores.get(store, 0) + int(-n * QUANTITY_SCALE)


def at_once(town: Town) -> Mapping[StoreId, Fraction]:
    """All that the bill can take of each store at one time, which is one cost to a store's cap (format.md, "Rates")."""
    out: dict[StoreId, Fraction] = {}
    for line in in_order(town):
        for store, n in price(town, line).stores.items():
            out[store] = out.get(store, NONE) + Fraction(n, QUANTITY_SCALE)
    return out
