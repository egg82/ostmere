"""The working's order in force and its feeds, as the economy keeps them (EN113, EN114)."""
from collections.abc import Callable, Mapping
from dataclasses import replace

from ...design.conditions import Fact, Value
from ...design.effects import StoreTarget
from ...design.ids import StateId
from ...design.parts.worked_out import FEEDS, OF_THE_ORDER, left_at
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from .chain import FED, SETTINGS, STANDS, Chain, InForce, chain_of, exact, rates_of
from ..changes import shift
from ..limits.floors import spare
from ..state import Economy
from ..stores import Town, acts


def _settings(town: Town) -> dict[StateId, Value]:
    said = {name: town.facts.value((Fact.STATE, name)) for name in SETTINGS}
    return {name: value for name, value in said.items() if not isinstance(value, frozenset)}


def _feeds(town: Town) -> int:
    said = town.facts.value(left_at(FEEDS))
    return said if isinstance(said, int) else 0


type AsIf = Mapping[StateId, Value]
"""The order the player has set, with these in it, in place of the one in force: what the next light would bring."""


def working(town: Town, as_if: AsIf | None = None) -> Chain | None:
    """What it gives now: by the last dawn's order, on the feeds that were paid for, and by all else as it stands."""
    return chain_of(town.plan, town.facts, _placed(town, as_if), town.economy.orders.feeds_paid)


def _placed(town: Town, as_if: AsIf | None) -> Mapping[StateId, Value]:
    if as_if is not None:
        return {**_settings(town), **as_if}
    placed = town.economy.orders.placed
    return _settings(town) if placed is None else placed


def by_the_order(town: Town, state: StateId, as_if: AsIf | None = None) -> Value:
    """A state that the sheets rule from the order, by the one in force."""
    said = InForce(town.plan, town.facts, _placed(town, as_if), town.economy.orders.feeds_paid).state(state)
    assert not isinstance(said, frozenset)
    return said


def gets(town: Town, state: StateId, as_if: AsIf | None = None) -> Value:
    """None for a thing that isn't on the list."""
    chain = working(town, as_if)
    return next((fed.gets.value for fed in chain.fed if fed.thing in FED[state]), None) if chain else None


GIVEN: Mapping[StateId, Callable[[Town], Value]] = {
    FEEDS: lambda town: town.economy.orders.feeds_paid,
    **{name: lambda town, name=name: gets(town, name) for name in FED},
    **{name: lambda town, name=name: by_the_order(town, name) for name in OF_THE_ORDER}}
"""What the economy says of the working in place of the sheets (economy/measures.py)."""


def _cost(town: Town) -> Mapping[StoreId, int]:
    """What one feed costs, asked as if those the player set were in force: the rate itself reads how many there are."""
    town = replace(town, facts=town.facts.supposing({(Fact.STATE, FEEDS): _feeds(town)}))
    out: dict[StoreId, int] = {}
    for effect in rates_of(town.plan.catalogue).feeding:
        if acts(town, effect):
            for target in effect.reaches:
                assert isinstance(target, StoreTarget)
                out[target.store] = out.get(target.store, 0) - int(exact(effect.amount) * QUANTITY_SCALE)
    return out


def _paid(town: Town, had: int) -> Economy:
    """One at a time up to the setting, until one can't be paid for."""
    asked, cost = _feeds(town), _cost(town)
    paid = had
    while paid < asked and all(spare(town, store) >= n for store, n in cost.items()):
        for store, n in cost.items():
            town = replace(town, economy=shift(town, store, -n))
        paid += 1
    return replace(town.economy, orders=replace(town.economy.orders, feeds_asked=asked, feeds_paid=paid))


def added(town: Town) -> Economy:
    """A feed is paid for as the player adds it. One taken off runs on, and put back the same day costs nothing."""
    if _feeds(town) == town.economy.orders.feeds_asked or not town.facts.holds(STANDS):
        return town.economy
    return _paid(town, town.economy.orders.feeds_paid)


def relit(town: Town) -> Economy:
    """A dawn: the order as it is set now comes into force, and the day's feeds are paid for."""
    if not town.facts.holds(STANDS):
        return town.economy
    return _paid(replace(town, economy=replace(town.economy, orders=replace(town.economy.orders, placed=_settings(town)))), 0)
