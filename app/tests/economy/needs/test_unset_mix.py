"""A mix that nobody has set looks after hunger and tiredness (SC41; format.md, "Standing cards"): being away is the same as staying while both
needs come and go, rest has its equal part and no more, and a mix that the player set does only what is in it."""
from collections.abc import Iterator
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.design.parts.town_needs import Gives, Meets, NeedOn, StoreEmpty, TownNeed, WorkedOut
from ashfall_app.design.cards import Standing
from ashfall_app.economy.needs.town import felt
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import mix, town
from tests.economy.small import OPEN, Played, card, line, small, through
from tests.economy.test_empty_stores import HOUR

NEEDS = (TownNeed("hungry", (NeedOn(StoreEmpty(StoreId("meals")), Fraction(20), ALWAYS),), ()),
         TownNeed("tired", (NeedOn(WorkedOut(Fraction(12)), Fraction(20), ALWAYS),), ()))
RESTS = Standing((), (), None, None, None, meets=Meets("tired", (Gives(Fraction(72), ALWAYS),)))
OTHERS = ("clay", "stone", "sand", "moss", "bark", "reeds", "flint", "resin")
"""So many that an equal part of the pot doesn't feed them all."""
END = 72 * HOUR
FACTS = {**OPEN, (Fact.STAGE, "cook_pot"): 1}


def made() -> Catalogue:
    cards = (line("cook_pot", {"meals": 6}, {"roots": 2}), line("dig", {"roots": 6}), *(line(other, {other: 1}) for other in OTHERS),
             card("rest", standing=RESTS))
    return replace(small(cards=cards, mouths=2), town_needs=NEEDS)


def begun() -> Played:
    now = town(made(), mix("idle"), mix("clay_only", clay=10_000), days={PLAYER: "idle", "m1": "clay_only"}, meals=10)
    return Played(now.economy, made(), FACTS)


def seen(every: int) -> Iterator[Played]:
    now = begun()
    for stop in (*range(every, END, every), END):
        yield through(now, stop)
        now = Played(now.economy, made(), FACTS)


def test_away_is_the_same_as_staying_while_both_needs_come_and_go() -> None:
    *_, whole = seen(END)
    looks = list(seen(1977))
    assert looks[-1].economy == whole.economy
    felt_then = [felt(look.now().town) for look in looks]
    for need in ("hungry", "tired"):
        on = [need in now for now in felt_then]
        assert sum(a and not b for a, b in zip(on, on[1:])) >= 2, f"{need} ends and comes on again"


def test_rest_has_an_equal_part_and_a_mix_that_is_set_does_what_it_says() -> None:
    both = 0
    for look in seen(1977):
        now = look.now()
        each, needs = now.table.each, felt(now.town)
        assert each[PersonId("m1")].keys() == {CardId("clay")}
        hands = each[PersonId("m0")]
        whole = sum(hands.values())
        if "tired" in needs:
            assert hands[CardId("rest")] == whole / 11
        if needs >= {"tired", "hungry"}:
            both += 1
            assert hands.keys() <= {CardId("rest"), CardId("dig"), CardId("cook_pot")}
    assert both
