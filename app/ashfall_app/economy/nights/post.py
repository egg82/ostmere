"""The post's own store of fuel (EN117 to EN119): its nights, the carts that go out to it, and how long it lasts."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.effects import Do, Effect, On, Per
from ...design.ids import EffectId, PlaceId
from ...design.parts.cart_load import CartLoad
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..changes import admitted, goes_in, held, shift
from ..limits.kinds import NIGHTS_OF_MEALS
from ..limits.floors import spare
from ..plan import NIGHTFALL, POST_FUEL, town_stores
from ..shares import NONE
from ..state import Economy, Load
from ..stores import Town, acts, amount_in, amounts, cap, put

POST, CHARCOAL = PlaceId("post"), StoreId("charcoal")
EATEN_THERE = "post, eaten there"
"""The `scope` of what the cold clamp makes, which the fire has before anything of the store and which is never kept."""
POST_EATS = (EffectId("ii-4/r_post_eats"), EffectId("ii-4/r_post_eats_walkers"))
"""What the post's own people eat of its store a day, shown and never taken: the carts keep it as it is (EN161)."""
FIRST_NIGHT, NIGHTS, A_NIGHT, WENT_OUT, CART = "post:first", "post:nights", "post:night", "post:out", "post:cart"
"""Tallies: the night between the hold and the news has burned; the nights since the news; what the last one took, in engine units; one of
them was short; and the dusk of the last day that a cart left on."""
LENT = "post:lent:"
"""A tally by rate: what its take of nights got out of its store, in engine units, to go back as the rate ends."""
MOST = 4
"""What `nights_left` never goes over, and the nights after the news that `post_dry` is about (EN117)."""


def sent_fuel(town: Town) -> Economy:
    """Today's cart leaves as soon as there is an order for one. A later change of the order doesn't call it back. A save that had
    the news before there was a store has the night before it burned now."""
    economy = town.economy
    if not (_news(town) and _held(town)):
        return economy
    if FIRST_NIGHT not in economy.tallies:
        economy = _first(town)
    if economy.tallies.get(CART) == economy.dusk:
        return economy
    filled, load = _loaded(replace(town, economy=economy))
    if not load:
        return economy
    economy = filled
    cart = Load(POST, POST_FUEL, load, economy.time, economy.dusk + NIGHTFALL)
    return replace(economy, loads=(*economy.loads, cart), tallies={**economy.tallies, CART: economy.dusk})


def robbed(economy: Economy, lost: int) -> Economy:
    """Raiders have had this much off what was on its way since the day before."""
    out = list[Load]()
    for load in economy.loads:
        gone = min(lost, load.amount) if _due(economy, load) else 0
        lost -= gone
        out.append(replace(load, amount=load.amount - gone))
    return replace(economy, loads=tuple(out))


def landed(town: Town) -> Economy:
    economy = town.economy
    if not (here := [load for load in economy.loads if _due(economy, load)]):
        return economy
    had = amount_in(economy, POST_FUEL)
    there = had + admitted(town, POST_FUEL, sum(load.amount for load in here), True)
    return replace(_with(economy, POST_FUEL, there), loads=tuple(load for load in economy.loads if load not in here))


def burned(town: Town) -> Economy:
    """The night that this dawn ends (EN118). One that would leave the fire out waits until the player has been told."""
    economy = town.economy
    if not _held(town):
        return economy
    if not _news(town):
        return economy if FIRST_NIGHT in economy.tallies else _first(town)
    need, there = _night(town), amount_in(economy, POST_FUEL)
    if not need or town.facts.value((Fact.OPEN, "o_far")) or town.facts.value((Fact.STATE, "far_pending")):
        return economy
    fed = any(acts(town, rate) for rate in town.plan.town_feeds)
    if need > there and not fed and not town.facts.value((Fact.SEEN, "last_night")):
        return economy
    tallies = {**economy.tallies, NIGHTS: economy.tallies.get(NIGHTS, 0) + 1, A_NIGHT: need}
    if need > there and not fed:
        tallies[WENT_OUT] = 1
    economy = replace(_with(economy, POST_FUEL, max(0, there - need)), tallies=tallies)
    if need > there and fed:
        economy = _with(economy, CHARCOAL, amount_in(economy, CHARCOAL) - min(need - there, spare(town, CHARCOAL)))
    return economy


def nights_left(town: Town) -> int | None:
    """Whole nights that the store lasts with no more carts. Its people may have walked home, and then it goes by the last night."""
    if not _news(town) or not town.facts.value((Fact.STATE, "post_short")):
        return None
    need = _night(town) or town.economy.tallies.get(A_NIGHT, 0)
    return min(MOST, amount_in(town.economy, POST_FUEL) // need) if need else MOST


def post_dry(town: Town, rates: Mapping[StoreId, Fraction]) -> bool:
    """On the order as it stands, one of the first nights after the news is short. A cart still to leave is filled out of the store as
    it will be by then: what is there now, and each day's net of `rates`, by the hour, as they run now (657 A). Those count no cart."""
    economy = town.economy
    if not town.facts.value((Fact.STATE, "kept")):
        return False
    if WENT_OUT in economy.tallies:
        return True
    there, need, most = amount_in(economy, POST_FUEL), _night(town), cap(town, POST_FUEL)
    comes, later = sum(load.amount for load in economy.loads if load.place == POST), town
    if economy.tallies.get(CART) != economy.dusk:
        later, more = _after(later)
        comes += more
    for _ in range(MOST - economy.tallies.get(NIGHTS, 0)):
        if there < need:
            return True
        there -= need
        there += goes_in(comes, max(0, most - there), most, True)
        later, comes = _after(_day_on(later, rates))
    return False


def _day_on(town: Town, rates: Mapping[StoreId, Fraction]) -> Town:
    """A day later, for looking ahead: each store that a cart takes of has had its day, and is never below none."""
    for rate in town.plan.at_post:
        stores = [rate.out_of] if rate.out_of else town_stores(town.plan.catalogue.effects[rate.load.rate]) if rate.load else ()
        for store in stores:
            by = max(int(rates.get(store, NONE) * 24 * QUANTITY_SCALE), -amount_in(town.economy, store))
            room = held(town, store).room
            town = replace(town, economy=shift(town, store, by if room is None else min(by, room)))
    return town


def _first(town: Town) -> Economy:
    need = _night(town)
    economy = _with(town.economy, POST_FUEL, max(0, amount_in(town.economy, POST_FUEL) - need))
    return replace(economy, tallies={**economy.tallies, FIRST_NIGHT: 1, A_NIGHT: need})


def in_post_meals(town: Town, effect: Effect) -> Effect:
    """A take of nights of the post's meals as the take of meals it is now, by what is eaten there a day."""
    if effect.unit != NIGHTS_OF_MEALS:
        return effect
    assert isinstance(effect.amount, Fraction)
    eaten = [rate for rate in map(town.plan.catalogue.effects.__getitem__, POST_EATS) if acts(town, rate)]
    night = sum((rate.amount for rate in eaten if isinstance(rate.amount, Fraction)), NONE)
    return replace(effect, unit=None, amount=effect.amount * night)


def noted_taken(town: Town, effect: Effect, after: Economy) -> Economy:
    """`after` with what a take of nights got, against `town` before it. A store that held less gave what it held."""
    if effect.unit != NIGHTS_OF_MEALS:
        return after
    (store,) = town_stores(effect)
    got = amount_in(town.economy, store) - amount_in(after, store)
    return replace(after, tallies={**after.tallies, LENT + effect.id: got}) if got else after


def given_back(town: Town) -> Economy:
    """What such a take got, back in its store as the rate ends, as far as there is room for it."""
    economy = town.economy
    for effect in town.plan.at_once:
        now = replace(town, economy=economy)
        if (name := LENT + effect.id) not in economy.tallies or acts(now, effect):
            continue
        (store,) = town_stores(effect)
        got, room = economy.tallies[name], held(now, store).room
        economy = shift(now, store, got if room is None else min(got, room))
        economy = replace(economy, tallies={n: v for n, v in economy.tallies.items() if n != name})
    return economy


def on_the_fire(rate: Effect) -> bool:
    """A share of the post's night, which is in no flow to be named: what multiplies the fire by night (iii-5/r_post_half)."""
    return rate.on is On.NEED and rate.op is Do.TIMES and not rate.cuts and POST_FUEL in town_stores(rate)


def _night(town: Town) -> int:
    """What one night takes of the store: the fire's, less what the clamp made that day."""
    fire = -_sum(town, {rate.id: rate.per is Per.NIGHT for rate in town.plan.at_post})
    for rate in town.plan.scaling:
        if on_the_fire(rate) and acts(town, rate):
            assert isinstance(rate.amount, Fraction)
            fire *= rate.amount
    return int(max(NONE, fire - _sum(town, {rate.id: _eaten(town, rate) for rate in town.plan.at_post})) * QUANTITY_SCALE)


def leaving(town: Town) -> tuple[tuple[EffectId, StoreId, int], ...]:
    """What the carts that leave day by day take of the town's stores (667): the rate that says so, its store, and a day's share in engine
    units. For the stores page alone: a load leaves at once with its cart."""
    if not (_news(town) and _held(town)):
        return ()
    out = list[tuple[EffectId, StoreId, int]]()
    for rate in _sends(town):
        if rate.out_of:
            out.append((rate.id, rate.out_of, int(_sum(town, {rate.id: True}) * QUANTITY_SCALE)))
        if rate.load:
            taken = town.plan.catalogue.effects[rate.load.rate]
            out.extend((taken.id, store, int(-n * QUANTITY_SCALE)) for store, n in (amounts(town, taken) if acts(town, taken) else ()))
    return tuple(out)


def _sends(town: Town) -> tuple[Effect, ...]:
    """The rates that fill a cart each day, as the order stands."""
    return tuple(rate for rate in town.plan.at_post if rate.per is Per.DAY and not _eaten(town, rate) and acts(town, rate))


def _loaded(town: Town) -> tuple[Economy, int]:
    """The day's cart as the order stands: the town's economy once it is filled, and what it brings the post, in engine units (655). It
    carries what is there of what it is filled with, if that is less than its load."""
    economy, load = town.economy, 0
    for rate in _sends(town):
        size = int(_sum(town, {rate.id: True}) * QUANTITY_SCALE)
        if rate.out_of:
            size = min(size, spare(replace(town, economy=economy), rate.out_of))
            economy = shift(replace(town, economy=economy), rate.out_of, -size)
        if rate.load:
            economy, size = _filled(replace(town, economy=economy), rate.load, size)
        load += size
    return economy, load


def _filled(town: Town, load: CartLoad, size: int) -> tuple[Economy, int]:
    """The town once the cart's load has left it, and what the cart is then worth where it arrives (657 B)."""
    economy, taken = town.economy, town.plan.catalogue.effects[load.rate]
    for store, n in amounts(town, taken) if acts(town, taken) else ():
        want = int(-n * QUANTITY_SCALE)
        took = min(want, spare(replace(town, economy=economy), store))
        economy = shift(replace(town, economy=economy), store, -took)
        if took < want:
            worth = town.plan.catalogue.effects[load.worth].amount
            assert isinstance(worth, Fraction)
            size = round(Fraction(took, QUANTITY_SCALE) * worth) * QUANTITY_SCALE
    return economy, size


def _after(town: Town) -> tuple[Town, int]:
    """For looking ahead: no load is counted that what the town has now can't fill."""
    economy, load = _loaded(town)
    return replace(town, economy=economy), load


def _eaten(town: Town, rate: Effect) -> bool:
    """The catalogue has the scope as the sheet says it; the plan's copy, which reaches the heap, has none."""
    return town.plan.catalogue.effects[rate.id].scope == EATEN_THERE


def _sum(town: Town, of: Mapping[EffectId, bool]) -> Fraction:
    return sum((n for rate in town.plan.at_post if of.get(rate.id) and acts(town, rate) for _, n in amounts(town, rate)), NONE)


def _due(economy: Economy, load: Load) -> bool:
    return load.place == POST and load.sent_at < economy.time and load.lands_at <= economy.time


def _with(economy: Economy, store: StoreId, amount: int) -> Economy:
    stores = {**economy.stores, store: put(amount, economy.time)}
    return replace(economy, stores={s: stores[s] for s in sorted(stores)})


def _held(town: Town) -> bool:
    return town.facts.value((Fact.STATE, "seam")) == "held" and POST_FUEL in town.economy.stores


def _news(town: Town) -> bool:
    return bool(town.facts.value((Fact.SEEN, "news")))
