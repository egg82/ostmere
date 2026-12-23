"""How each store stands for those that fill it and draw on it: full, empty, wanted by a pile, backed, and who goes without first."""
from collections.abc import Mapping

from ...design.evaluate import first
from ...engine.core.ids import CardId, StoreId
from ..shares import Held, Source
from ..stores import EMPTY, FED_LAST, Town, amount_in, is_short, open_backings


def how_held(town: Town, wants: Mapping[tuple[CardId, StoreId], int], caps: Mapping[StoreId, int]) -> dict[StoreId, Held]:
    behind: dict[StoreId, tuple[Source, StoreId]] = {b.store: (b.source, b.reserve) for b in open_backings(town)}
    out: dict[StoreId, Held] = {}
    for store, top in caps.items():
        there, parted, dry = amount_in(town.economy, store), store in town.economy.parted, is_short(town.economy, store)
        out[store] = Held(there >= top, there == 0 or parted and dry, there >= top or parted and not dry, there > top,
                          tuple(card for card, s in wants if s == store), behind.get(store),
                          town.economy.orders.splits.get(store, {}), first_out(town, store), FED_LAST.get(store, ()))
    return out


def first_out(town: Town, store: StoreId) -> tuple[str, ...]:
    state = town.plan.catalogue.states.get(EMPTY[store]) if store in EMPTY else None
    listed = first(state.goes_out, town.facts.holds) if state else None
    return tuple(one for named in listed or () for one in (named, *town.plan.beside.get(named, ())))
