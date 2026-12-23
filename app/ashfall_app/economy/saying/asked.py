"""A town as a line asks of it, and what the modules that work its numbers out share."""
from fractions import Fraction
from functools import cached_property

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.conditions import Facts
from ...design.effects import Effect, StoreTarget
from ...design.saying.sums import NoNumber
from ...design.sum_index import item_key
from ...design.sum_language import Ref
from ...engine.core.ids import CardId
from ..loop import Instant, Loop
from ..state import Economy

HOUR, DAY = 3600, 24


class TownAsked:
    """One save as it stands. Nothing is worked out before a line asks."""

    def __init__(self, economy: Economy, catalogue: Catalogue, facts: Facts) -> None:
        self._economy, self.catalogue, self.facts = economy, catalogue, facts

    @cached_property
    def at(self) -> Instant:
        return Loop(self._economy, self.catalogue, self.facts).now()

    def card(self, ref: Ref) -> Card:
        return self.catalogue.cards[CardId(ref.parts[0])]


def amount(effect: Effect) -> Fraction:
    if not isinstance(effect.amount, Fraction):
        raise NoNumber(effect.id)
    return effect.amount


def of(effect: Effect, item: str) -> bool:
    return any(isinstance(t, StoreTarget) and t.store == item for t in effect.reaches) or item_key(effect.of) == item


def there[T](value: T | None, ref: Ref) -> T:
    if value is None:
        raise NoNumber(ref.text)
    return value
