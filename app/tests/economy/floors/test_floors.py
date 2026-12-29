"""What a floor stops and what goes under it (format.md, "Rates"), and a store with no cap."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Value
from ashfall_app.design.effects import Do, Effect, On, Per, StoreTarget
from ashfall_app.design.ids import PersonId
from ashfall_app.design.records import Move
from ashfall_app.economy.cards import Wait, waits
from ashfall_app.economy.changes import move, pay
from ashfall_app.economy.plan import plan_of, town_stores
from ashfall_app.economy.settling.signs import signed
from ashfall_app.economy.stores import cap
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE, units
from tests.economy.small import DAY, HOUR, OPEN, begun, card, rate, small, there, through
from tests.economy.nights.test_nights import a_day
from tests.economy.test_spoiling import spoils
from tests.economy.towns import holding


def floor(amount: int, store: str = "hair") -> Effect:
    return rate("least", On.FLOOR, store, amount, Per.STANDING, Do.SET)


def bill(amount: int = 6, store: str = "hair") -> Effect:
    return rate("fired", On.STORE, store, -amount, Per.ONCE)


def fired(made: Catalogue, held: int) -> Fraction:
    loop = begun(holding(hair=held), made)
    through(loop, HOUR)
    return there(loop.economy, "hair")


def test_a_card_does_not_take_what_is_under_the_floor() -> None:
    lay = card("lay", {"hair": 6})
    made = small(floor(1), cards=(lay,))
    assert Wait.PILE in waits(begun(holding(hair=6), made).now().town, lay)
    assert Wait.PILE not in waits(begun(holding(hair=7), made).now().town, lay)


def test_an_answers_cost_stops_at_the_floor() -> None:
    cost = replace(bill(), op=Do.TAKE, amount=Fraction(6))
    loop = begun(holding(hair=4), small(floor(1)))
    economy, moved = pay(loop.now().town, cost)
    assert there(economy, "hair") == 1 and moved == {StoreId("hair"): -units(3)}


def test_a_fired_rate_stops_at_the_floor() -> None:
    assert fired(small(floor(1), bill()), 4) == 1


def test_a_fired_rate_that_is_past_the_floor_takes_down_to_nothing() -> None:
    past = replace(bill(), past_floor=True)
    assert [fired(small(floor(3), past), held) for held in (10, 4)] == [4, 0]


def test_a_scenes_take_goes_under_the_floor() -> None:
    loop = begun(holding(hair=4), small(floor(3)))
    economy, _ = move(loop.now().town, Move(ALWAYS, StoreId("hair"), Fraction(2), True))
    assert there(economy, "hair") == 2


def test_what_spoils_at_a_dawn_stops_at_the_floor() -> None:
    assert a_day(small(floor(10), spoils("film", "hair", "1/2")), OPEN, hair=12) == {"hair": 10}


def test_a_floor_is_gone_when_its_when_ends() -> None:
    lay = card("lay", {"hair": 6})
    held: dict[Name, Value] = {**OPEN, (Fact.STATE, "kept"): True}
    made = small(replace(floor(1), when=Atom(Fact.STATE, "kept")), cards=(lay,))
    assert Wait.PILE in waits(begun(holding(hair=6), made, held).now().town, lay)
    assert Wait.PILE not in waits(begun(holding(hair=6), made).now().town, lay)


def opening(no_cap: bool) -> Catalogue:
    kept = replace(rate("kept", On.STORE, "set_by", 1632, Per.ONCE, Do.SET), no_cap=no_cap)
    return small(kept, rate("more", On.STORE, "set_by", 500, Per.ONCE))


def test_a_store_opened_with_no_cap_is_never_full() -> None:
    loop = begun(holding(), opening(True))
    through(loop, DAY)
    assert there(loop.economy, "set_by") == 2132
    assert cap(loop.now().town, StoreId("set_by")) > units(10 ** 9)


def test_without_the_field_the_store_has_the_cap_of_any_other() -> None:
    loop = begun(holding(), opening(False))
    through(loop, DAY)
    assert cap(loop.now().town, StoreId("set_by")) == units(36) and there(loop.economy, "set_by") == 2132  # what comes once goes in past it (847)


RESERVE, KEPT, DRAW = "reserve_meals", "iii-9/r_reserve_kept", "iii-9/r_reserve_draw"


def the_reserve(made: Catalogue, crossed: bool) -> Catalogue:
    """The real reserve's rates alone, before or after the sheets say that its store has no cap."""
    effects = {e.id: replace(e, no_cap=crossed and e.id == KEPT) for e in made.effects.values()
               if e.id in (KEPT, DRAW, "iii-9/r_floor", "iii-9/r_floor_none")}
    return replace(made, effects=effects, cards={},
                   people={PersonId(f"m{n}"): (Case(ALWAYS, True),) for n in range(8)})


def table_facts(margin: bool) -> dict[Name, Value]:
    return {(Fact.OPENED, "iii-9"): True, (Fact.STATE, "table_way"): "reserve", (Fact.STATE, "hoard_now"): None if margin else "draw",
            (Fact.STAGE, "cook_pot"): 1}


def reserve_after(made: Catalogue, crossed: bool, margin: bool, start: int | None) -> Fraction:
    stores = {"meals": 0} | ({} if start is None else {RESERVE: start})
    loop = begun(holding(**stores), the_reserve(made, crossed), table_facts(margin))
    through(loop, 168 * HOUR)
    return Fraction(loop.economy.stores[StoreId(RESERVE)].start_value, QUANTITY_SCALE) if StoreId(RESERVE) in loop.economy.stores else Fraction(-1)


def test_the_real_reserve_opens_full_once_its_store_has_no_cap(made: Catalogue) -> None:
    assert reserve_after(made, False, True, None) == -1
    loop = begun(holding(meals=36), the_reserve(made, True), table_facts(True))
    through(loop, HOUR)
    assert there(loop.economy, RESERVE) == 1632


def test_the_real_pot_draws_on_the_reserve_down_to_its_floor(made: Catalogue) -> None:
    """A week on an empty store: eight mouths eat more than what stands above either floor."""
    only = the_reserve(made, True)
    for margin, least in ((True, 150), (False, 0)):
        stores = holding(meals=0, **{RESERVE: 200})
        loop = begun(replace(stores, spent={only.effects[k].id: 1 for k in only.effects if k == KEPT}), only, table_facts(margin))
        eaten = -loop.now().table.rates[StoreId(RESERVE)]
        assert (200 - least) / eaten < 168
        through(loop, 168 * HOUR)
        assert there(loop.economy, RESERVE) == least


def test_only_the_wolf_hair_and_the_reserve_have_a_floor(made: Catalogue) -> None:
    floored = {t.store for e in made.effects.values() if e.on is On.FLOOR for t in e.reaches if isinstance(t, StoreTarget)}
    assert floored == {StoreId("wolf_hair"), StoreId(RESERVE)}


def test_nothing_draws_a_floored_store_evenly_but_a_reserve(made: Catalogue) -> None:
    """An evenly-running rate or a card at work takes what is there: only the reserve draw stops at a floor."""
    assert not drawing_past(made)


def drawing_past(made: Catalogue) -> list[str]:
    plan = plan_of(made)
    floored = set(plan.floors)
    rates = [e.id for e in (*plan.even, *plan.nightly) if floored & set(town_stores(e)) and signed(e) < 0]
    worked: list[Card] = [c for c in plan.standing if c.standing and floored & {s for s, _ in c.standing.takes}]
    return [*rates, *(str(CardId(c.id)) for c in worked)]
