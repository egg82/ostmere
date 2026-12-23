"""The needs of the opening: what fills them, what they slow, and the second at which each sets in."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import PLAYER, EffectId, StateId
from ashfall_app.design.opening.needs import Need, NeedFill, NeedSlows
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.hands.people import fit
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.small import HOUR, OPEN, Played, begun, counted, line, rate, small, there, through
from tests.economy.towns import holding

COLD, HUNGRY, TIRED = (StateId(s) for s in ("cold", "hungry", "tired"))
FIRE, REST = EffectId("fire"), CardId("rest")
NEEDS = (Need(StoreId("warmth"), NeedFill(FIRE, None, Fraction(7200)), NeedSlows(COLD, ALWAYS, Fraction(4, 5))),
         Need(StoreId("fullness")),
         Need(StoreId("energy"), NeedFill(None, REST, Fraction(2400)), NeedSlows(TIRED, ALWAYS, Fraction(1, 2))))
LEVELS = {COLD: ("warmth", 5), HUNGRY: ("fullness", 6), TIRED: ("energy", 6)}
DRAINS = (rate("hunger", On.NEED, "fullness", 60), rate("weariness", On.NEED, "energy", 54),
          rate("hungrier", On.NEED, "energy", Fraction(3, 2), op=Do.TIMES, when=Atom(Fact.STATE, "hungry")))
CAPS = tuple(rate(f"cap_{s}", On.CAP, s, 10, Per.STANDING, Do.SET) for s in ("warmth", "fullness", "energy"))


def opening(needs: tuple[Need, ...] = NEEDS) -> Catalogue:
    made = small(*DRAINS, *CAPS, rate("chill", On.NEED, "warmth", 3600), rate("fire", On.NEED, "wood", 6),
                 cards=(line("rest", {"nothing": 1}),), stores=("wood",))
    states = {s: StateDef(s, StateKind.FLAG, (), None, None, measured=True, level=Level(Measures.NEED, of, True, Fraction(3), Fraction(ends)))
              for s, (of, ends) in LEVELS.items()}
    return replace(made, states={**made.states, **states}, needs=needs)


def turned(loop: Played, state: StateId) -> int:
    assert loop.run(HOUR, frozenset({state})) is None and loop.turned
    return loop.economy.time


def town_of(loop: Played) -> Town:
    return loop.now().town


def test_hungry_and_tired_set_in_at_mains_seconds() -> None:
    """tests/game/opening/plays.jsonl, base: hungry at 420, and tired at 452, as the hungry tire half as fast again."""
    full = holding(fullness=10, energy=10, warmth=10, wood=10)
    assert turned(begun(full, opening()), HUNGRY) == 420
    assert turned(begun(full, opening()), TIRED) == 452


@pytest.mark.parametrize("cut", [1, 211, 419, 420, 421, 451])
def test_a_cut_anywhere_gives_the_same_save(cut: int) -> None:
    full = holding(fullness=10, energy=10, warmth=0, wood=1)
    whole = through(begun(full, opening()), 1000).economy
    first = through(begun(full, opening()), cut).economy
    assert through(begun(first, opening()), 1000).economy == whole


def test_a_fire_warms_while_it_has_wood_and_not_after() -> None:
    """It gives two a second and the cold takes one. Without wood the warmth falls at one a second."""
    assert there(through(begun(holding(warmth=4, wood=5), opening()), 3).economy, "warmth") == 7
    assert there(through(begun(holding(warmth=9, wood=0), opening()), 3).economy, "warmth") == 6


@pytest.mark.parametrize(("hands", "gains"), [(1, 2400), (Fraction(1, 2), 1200)])
def test_rest_fills_at_the_pace_of_the_hands_on_it(hands: Fraction, gains: int) -> None:
    after = through(begun(holding(energy=1, fullness=10, warmth=10, wood=10), opening(), hands={"rest": hands}), 6).economy
    assert there(after, "energy") == 1 + Fraction(6 * (gains - 54), 3600)


@pytest.mark.parametrize(("held", "pace"), [({"warmth": 10, "energy": 10}, 1), ({"warmth": 3, "energy": 10}, Fraction(4, 5)),
                                            ({"warmth": 10, "energy": 3}, Fraction(1, 2)), ({"warmth": 3, "energy": 3}, Fraction(2, 5))])
def test_the_cold_and_the_tired_have_slower_hands(held: Mapping[str, int], pace: Fraction) -> None:
    loop = begun(holding(fullness=10, wood=0, **held), opening())
    assert fit(town_of(loop), PLAYER) == pace


def test_a_catalogue_without_needs_has_whole_hands() -> None:
    assert fit(town_of(begun(holding(warmth=0, energy=0, wood=0), opening(()))), PLAYER) == 1


def test_a_need_ends_at_its_other_level() -> None:
    loop = begun(holding(warmth=3, wood=5, fullness=10, energy=10), opening())
    through(loop, 1)
    assert counted(loop, "cold") is True
    through(loop, 4)
    assert counted(loop, "cold") is False


@pytest.mark.parametrize(("lit", "pace", "gains"), [(False, 1, 2400), (True, Fraction(4, 5), 3600)])
def test_what_waits_for_a_card_that_is_done(lit: bool, pace: Fraction, gains: int) -> None:
    """The cold slows nobody before the fire is struck, and rest gives more once there is a stool."""
    done = Atom(Fact.STATE, "lit")
    needs = (Need(StoreId("warmth"), None, NeedSlows(COLD, done, Fraction(4, 5))),
             Need(StoreId("energy"), NeedFill(None, REST, Fraction(2400), (Case(done, Fraction(3, 2)),))))
    loop = begun(holding(warmth=0, wood=0, fullness=10, energy=5), opening(needs), {**OPEN, (Fact.STATE, "lit"): lit}, hands={"rest": 1})
    assert fit(town_of(loop), PLAYER) == pace
    assert there(through(loop, 4).economy, "energy") == 5 + Fraction(4 * (gains - 54), 3600)
