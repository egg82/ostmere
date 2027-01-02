"""How each store stands for those that fill it and draw on it: full, empty, wanted by a pile, backed, and who goes without first."""
from collections.abc import Callable, Mapping

from ...design.evaluate import first
from ...design.ids import EffectId, StateId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..shares import Held, Source, Table, Use, Worker, drawn_on
from ..cardlife.aside import first_started, gathers, kept
from ..stores import DRY_WOOD, LAMP_OIL, Town, amount_in, is_out, is_short, open_backings
from .cellar import packed
from .floors import floor, gathers_from, spare

EMPTY: Mapping[StoreId, StateId] = {DRY_WOOD: StateId("wood_out"), StoreId("charwood"): StateId("charwood_out"),
                                    StoreId("fat"): StateId("fat_out")}
"""The state that says each of these is empty. Its `goes_out` is what goes out, and in which order (EN56)."""
FED_LAST: Mapping[StoreId, tuple[EffectId, ...]] = {LAMP_OIL: tuple(EffectId(name) for name in (
    "iv-7/r_road_plain_oil", "iv-7/r_carry_oil", "iv-7/r_beacon_oil", "iv-7/r_lodge_plain_oil", "v-3/r_crew_lit_oil"))}
"""What has only what all the others leave of an empty store: the lamps of the road north (EN129). No field in the sheets tells them
from the town's."""
SPENT: Mapping[StateId, tuple[StoreId, int]] = {StateId("no_pelts"): (StoreId("pelts"), QUANTITY_SCALE),
                                                StateId("no_fat"): (StoreId("fat"), 1)}
"""The empty states that stop a rate which draws on the store, and the engine units above its floor under which each comes to hold. It holds until there
is an hour of what drew on the store (format.md, "Rates"): such a rate would else stop and start at the mark. The tally of the state's own
name is the amount that ends it."""


def spent(town: Town, state: StateId) -> bool:
    store, under = SPENT[state]
    return spare(town, store) < town.economy.tallies.get(state, under) or store in EMPTY and is_out(town, store)


def spent_turns(town: Town, state: StateId) -> tuple[tuple[StoreId, int], ...]:
    store, under = SPENT[state]
    least = floor(town, store)
    return (store, least + under), (store, least + town.economy.tallies.get(state, under))


def spent_kept(town: Town, hour: Callable[[StoreId], int]) -> dict[str, int]:
    """`hour` is what everything that draws on a store asks in an hour, 0 where nothing does."""
    out: dict[str, int] = {}
    for state, (store, under) in SPENT.items():
        there, ends = spare(town, store), town.economy.tallies.get(state)
        if ends is None and there < under and (again := hour(store)):
            out[state] = under - 1 + again
        elif ends is not None and there < ends:
            out[state] = ends
    return out


def how_held(town: Town, wants: Mapping[tuple[CardId, StoreId], int], caps: Mapping[StoreId, int],
             running: tuple[Use, ...], workers: tuple[Worker, ...]) -> dict[StoreId, Held]:
    behind: dict[StoreId, tuple[Source, StoreId]] = {b.store: (b.source, b.reserve) for b in open_backings(town)}
    aside = kept(town, wants)
    filled = {store for store, top in caps.items() if amount_in(town.economy, store) >= top or packed(town, store)}
    first, drawn = gathers(town, wants, caps.keys() - aside.keys()), drawn_on(running, workers)
    spare_to = {**first, **first_started(town, wants, filled - aside.keys())}
    out: dict[StoreId, Held] = {}
    for store, top in caps.items():
        there, parted, dry = amount_in(town.economy, store), store in town.economy.parted, is_short(town, store)
        full = store in filled
        least, level = gathers_from(town, store) or (0, 0)
        under = tuple(use.source for use in running if any(s == store for s, _ in use.takes)) if there < least else ()
        job, left_by = (None, under) if under else aside.get(store, (spare_to.get(store) if full else first.get(store) if there >= least else None, ()))
        kept_from_job = job is None or floor(town, store, town.plan.catalogue.cards[job]) > 0
        half = job is not None and store not in aside and store in drawn and there <= top and there >= least
        wanted_by = _spare_to(wants, store, job)
        out[store] = Held(full or job is not None and not half, there <= least or parted and dry, full or parted and not dry, there > top, wanted_by,
                          behind.get(store), town.economy.orders.splits.get(store, {}), first_out(town, store), FED_LAST.get(store, ()), job if half else None, there < level and kept_from_job, left_by)
    return out


def _spare_to(wants: Mapping[tuple[CardId, StoreId], int], store: StoreId, started: CardId | None) -> tuple[CardId, ...]:
    """A full store's spare goes whole to one build, started or in Next, which `rooms.laid_for` names too (863, 1100). Where there is none, to all that
    want it."""
    return (started,) if started is not None else tuple(card for card, s in wants if s == store)


def gone_out(town: Town, table: Table, store: StoreId) -> tuple[str, ...]:
    """What on the list of an empty store wants some of it and gets none, in the order it went out."""
    none = stopped(table, store)
    return tuple(name for name in first_out(town, store) if name in none)


def stopped(table: Table, store: StoreId) -> frozenset[str]:
    """What wants some of a store and gets none, whether or not its `goes_out` lists it."""
    return frozenset(str(line.source) for line in table.lines if line.store == store and line.want < 0 and not line.gets)


def first_out(town: Town, store: StoreId) -> tuple[str, ...]:
    """The first to go out first."""
    return tuple(reversed(fed_order(town, store)))


def fed_order(town: Town, store: StoreId) -> tuple[EffectId, ...]:
    """What the store's `goes_out` names, the first fed first: that list read from its end, until the player moves one (SC82). One that
    the player's order doesn't have yet stands after the one it follows in the sheet's."""
    state = town.plan.catalogue.states.get(EMPTY[store]) if store in EMPTY else None
    usual = tuple(reversed((first(state.goes_out, town.facts.holds) if state else None) or ()))
    if not (saved := town.economy.orders.fed.get(store)):
        return usual
    out = [name for name in saved if name in usual]
    for at, name in enumerate(usual):
        if name not in out:
            out.insert(out.index(usual[at - 1]) + 1 if at else 0, name)
    return tuple(out)


def draining(town: Town, store: StoreId) -> tuple[EffectId, ...]:
    """Of `fed_order`, those that hold now."""
    effects, holds = town.plan.catalogue.effects, town.facts.holds
    return tuple(name for name in fed_order(town, store) if holds(effects[name].when))
