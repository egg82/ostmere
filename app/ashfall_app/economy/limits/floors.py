"""The least a store is drawn down to (format.md, "Rates"), and the reserve behind the pot."""
from fractions import Fraction

from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..plan import town_stores
from ..stores import Backing, Town, acts, amount_in


def backings_now(town: Town) -> tuple[Backing, ...]:
    """The reserve behind the pot (EN124)."""
    return tuple(Backing(e.id, store, e.out_of, Fraction(floor(town, e.out_of), QUANTITY_SCALE))
                 for e in town.plan.draws if e.out_of and acts(town, e) for store in town_stores(e))


def floor(town: Town, store: StoreId) -> int:
    """In engine units. The least a store is drawn down to (format.md, "Rates")."""
    return max((int(e.amount * QUANTITY_SCALE) for e in town.plan.floors.get(store, ()) if isinstance(e.amount, Fraction) and acts(town, e)),
               default=0)


def spare(town: Town, store: StoreId) -> int:
    """What a cost or a need can take. A scene's takes go by what is there: the working on the wolves is one, and may go under."""
    return max(0, amount_in(town.economy, store) - floor(town, store))
