"""A line that `lowers` a setting: it is paid as far down the setting's values as the stores go, and raising the setting again costs what the
line's `back` comes to for all that this brings back."""
from collections.abc import Iterator, Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import BillLine, Sets, SetTo
from ...design.catalogue import Catalogue
from ...design.conditions import Cases, Fact, Name, Value
from ...design.evaluate import first, reads
from ...design.ids import StateId
from ...design.until_change.same import Same
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..settling.once import once
from ..stores import Town
from .prices import Price, price, rates

_BY_RULE = Same[Mapping[str, Cases[Value]]]()


def line_of(catalogue: Catalogue, setting: StateId) -> BillLine | None:
    return next((line for line in catalogue.bill if line.lowers == setting), None)


def ways(town: Town, line: BillLine) -> Iterator[tuple[Town, Sets]]:
    """The town as it is, then as it would be with the setting at each lower value, with what puts it there."""
    yield town, {}
    if line.lowers is None:
        return
    values, now = _values(town, line), town.facts.value((Fact.STATE, line.lowers))
    for value in values[values.index(now) + 1 if now in values else 0:]:
        yield _at(town, line, value), {**line.unpaid_sets, line.lowers: SetTo(value)}


def raising(town: Town, line: BillLine, value: Value) -> Price:
    """What it costs to put the setting at `value` now. Lowering it gives nothing back."""
    then = _again(_at(town, line, value), line)
    return Price({store: n - then.get(store, 0) for store, n in _again(town, line).items() if n > then.get(store, 0)}, ())


def over(town: Town, line: BillLine) -> Sets:
    """What clears the marks that lowering the setting left. Empty: there are none."""
    return {state: SetTo(None) for state in line.unpaid_sets if line.lowers and town.facts.value((Fact.STATE, state))}


@once
def highest(town: Town) -> tuple[Mapping[StoreId, Fraction], ...]:
    """What each such line that has joined asks for the setting's highest value, whatever it is at now: at a turn of its season, and today for
    raising it that far."""
    out = list[Price]()
    for line in town.plan.catalogue.bill:
        if line.lowers and town.facts.holds(line.joins) and (values := _values(town, line)):
            out += [price(_at(town, line, values[0], season), line) for season in sorted(line.seasons)]
            out.append(raising(town, line, values[0]))
    return tuple({store: Fraction(n, QUANTITY_SCALE) for store, n in cost.stores.items()} for cost in out)


def _values(town: Town, line: BillLine) -> tuple[Value, ...]:
    """The values of the setting that can be picked now, the highest first, as the sheets list them."""
    cases = next(s.values for card in town.plan.catalogue.cards.values() for s in card.settings if s.state == line.lowers)
    return first(cases, town.facts.holds) or ()


def _at(town: Town, line: BillLine, value: Value, season: str | None = None) -> Town:
    told: dict[Name, Value | frozenset[str]] = {(Fact.STATE, str(line.lowers)): value, **({(Fact.STATE, "season"): season} if season else {})}
    facts, rules = town.facts.supposing(told), _BY_RULE.of(town.plan.catalogue, lambda: _by_rule(town.plan.catalogue))
    told |= {(Fact.STATE, name): first(rule, facts.holds) for name, rule in rules.items()}
    return replace(town, facts=town.facts.supposing(told))


def _by_rule(catalogue: Catalogue) -> Mapping[str, Cases[Value]]:
    """The states that go by such a setting. A town's facts have most rules' answers from the story, which knows nothing of what is supposed."""
    settings = {(Fact.STATE, str(line.lowers)) for line in catalogue.bill if line.lowers}
    return {name: rule for name, rule in catalogue.rules.items() if any(not settings.isdisjoint(reads(case.when)) for case in rule)}


def _again(town: Town, line: BillLine) -> Mapping[StoreId, int]:
    return rates(town, line.back if isinstance(line.back, tuple) else ()).stores
