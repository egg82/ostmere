"""EN125 and what a night takes."""
from collections.abc import Mapping
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Name, Value
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.economy.steps import dawn, run
from tests.economy.small import DAY, OPEN, rate, small, there
from tests.economy.towns import facts_of, holding

type Oils = tuple[Fraction, Fraction]


def a_day(made: Catalogue, facts: Mapping[Name, Value], **stores: int) -> dict[str, Fraction]:
    """What is in each store after a day and the dawn that ends it."""
    economy = holding(**stores)
    while economy.time < DAY:
        economy = run(economy, made, facts_of(made, facts), DAY, 1).economy
    economy = dawn(economy, made, facts_of(made, facts), frozenset(), 1).economy
    return {store: there(economy, store) for store in economy.stores}


def test_fat_goes_on_filling_as_the_tallow_starts() -> None:
    turned = Atom(Fact.SEEN, "fog_turn")
    made = small(rate("kitchen", On.STORE, "fat", 4, Per.DAY), rate("tallow", On.STORE, "lamp_nights", 6, Per.NIGHT, when=turned))
    assert a_day(made, OPEN, fat=10, lamp_nights=2) == {"fat": 14, "lamp_nights": 2}
    assert a_day(made, {**OPEN, (Fact.SEEN, "fog_turn"): True}, fat=10, lamp_nights=2) == {"fat": 14, "lamp_nights": 8}


def test_the_real_kitchen_fills_both(made: Catalogue) -> None:
    before: dict[Name, Value] = {**{(Fact.OPENED, s.id): True for s in made.stretches if s.act <= 3 or s.id == "iv-5"},
                                 (Fact.SEEN, "first_shift"): True, (Fact.STATE, "o_kitchen"): "renderer"}
    after = {**before, (Fact.SEEN, "fog_turn"): True}
    old, new = (a_day(made, facts, fat=20, lamp_nights=30) for facts in (before, after))
    plain = a_day(made, {**after, (Fact.STATE, "o_kitchen"): "stewpot"}, fat=20, lamp_nights=30)
    assert old["fat"] == new["fat"] > 20 and old["lamp_nights"] == 30
    assert new["lamp_nights"] - plain["lamp_nights"] == 12 - 6


def test_a_night_takes_what_is_there_in_equal_parts_and_spoils_the_rest() -> None:
    lamps = [rate(name, On.NEED, "fat", 6, Per.NIGHT) for name in ("camp", "gate")]
    spoils = rate("ash", On.NEED, "meat", "1/4", Per.DAY, Do.SET, unit="fraction")
    made = small(*lamps, rate("scraps", On.STORE, "fat", 2, Per.NIGHT), rate("fed", On.NEED, "meat", 4, Per.NIGHT), spoils)
    assert a_day(made, OPEN, fat=20, meat=24) == {"fat": 10, "meat": 15}
    assert a_day(made, OPEN, fat=3, meat=3) == {"fat": 0, "meat": 0}
