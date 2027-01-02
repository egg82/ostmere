"""The largest single cost asked of a store, which its cap is never below (format.md, "Rates")."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.effects import Effect, StoreTarget
from ...design.ids import EffectId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId, OfferId, StoreId
from ..limits.runs import could_take
from ..plan import plan_of
from ..settling.by_facts import answers_take
from ..shares import NONE
from ..stores import Town
from .lowered import highest
from .prices import at_once

_TAKERS, _BILLED = Same[Mapping[StoreId, frozenset[CardId]]](), Same[frozenset[StoreId]]()


def largest(town: Town, store: StoreId) -> Fraction:
    """The largest that one stage of an open build, one answer to an open question, or one change of an answer given, takes of it. All that the
    season's bill can take at once is one cost too, and so is what the highest value of a setting it lowers asks. No price is worked out that can't take of the store."""
    catalogue = town.plan.catalogue
    takers = _TAKERS.of(catalogue, lambda: _takers(catalogue)).get(store, frozenset())
    single = [*(town.takes(town, card, None) for card in town.builds if card.id in takers), *answers_take(catalogue, town.facts)]
    if store in _BILLED.of(catalogue, lambda: _billed(catalogue)):
        single += [at_once(town), *highest(town)]
    return max((NONE, *(price[store] for price in single if store in price)))


def _takers(catalogue: Catalogue) -> Mapping[StoreId, frozenset[CardId]]:
    """By store, the builds with a stage that could ever take of it."""
    could = {card.id: could_take(catalogue, card) for card in plan_of(catalogue).builds}
    return {store: frozenset(card for card, stores in could.items() if store in stores) for store in frozenset[StoreId]().union(*could.values())}


def _billed(catalogue: Catalogue) -> frozenset[StoreId]:
    """The stores that a line of the bill could ever take of, by a rate or by an answer's cost."""
    names = [name for line in catalogue.bill for name in (*line.price, *(line.back if line.lowers and isinstance(line.back, tuple) else ()))]
    rates: list[Effect] = [effect for name in names if (effect := catalogue.effects.get(EffectId(name)))]
    rates += [effect for name in names if (question := catalogue.questions.get(OfferId(name))) for answer in question.answers for case in answer.cost for effect in case.value]
    return frozenset(target.store for rate in rates for target in rate.reaches if isinstance(target, StoreTarget))
