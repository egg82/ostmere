"""A player who gathers and cooks by turns while away, and something turns on the way: the same save as with nothing reused.
Each test first says that the thing happened, and that instants on both sides of it were reused."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import Do, Effect, On, Per, SkillTarget
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.design.opening.needs import Need
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import AmountMark, MixRule, OnStore
from ashfall_app.engine.core.ids import MixId, SkillId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE, units
from ashfall_app.game.save import Save
from tests.economy.small import DAY, rate
from tests.game.stops.cooking import POT, ROOTS, SPAN, around, away, begun, cooking, pot

COLD = StateId("cold")
FORAGING = SkillId("foraging")


def held(save: Save, store: str) -> Fraction:
    town = save.economy
    return Fraction(town.stores[StoreId(store)].start_value, QUANTITY_SCALE)


def pots(save: Save) -> int:
    return state_of(save.economy, POT).stage


def test_a_mark_that_a_condition_reads_is_crossed_in_the_middle_of_a_round(monkeypatch: pytest.MonkeyPatch) -> None:
    """The warmth falls through its mark at 402 s, whatever the hands do, and wood is burnt only from then on."""
    made = cooking(rate("chill", On.NEED, "warmth", 60), rate("cap_warmth", On.CAP, "warmth", 10, Per.STANDING, Do.SET),
                   rate("burn", On.STORE, "wood", -60, when=Atom(Fact.STATE, "cold")), stores=("warmth",))
    cold = StateDef(COLD, StateKind.FLAG, (), None, None, measured=True, level=Level(Measures.NEED, "warmth", True, Fraction(33, 10), Fraction(9)))
    made = replace(made, states={**made.states, COLD: cold}, needs=(Need(StoreId("warmth")),))
    gone = away(monkeypatch, begun(made, warmth=10, wood=100), made)
    assert held(gone.save, "wood") == 100 - Fraction(SPAN - 402, 60)
    assert around(gone, 402)


def test_dusk_falls_inside_a_round(monkeypatch: pytest.MonkeyPatch) -> None:
    """Oil is burnt from dusk, at 401 s."""
    made = cooking(rate("lamps", On.NEED, "lamp_nights", 12, Per.NIGHT), stores=("lamp_nights",))
    save = begun(made, first_dawn=DAY // 2 + 401, lamp_nights=50)
    assert save.economy.dusk == 401
    gone = away(monkeypatch, save, made)
    assert held(gone.save, "lamp_nights") < 50
    assert around(gone, 401)


def test_a_rules_line_on_a_store_lies_between_two_rounds(monkeypatch: pytest.MonkeyPatch) -> None:
    """Broth comes seven at a time, so it is never at the hundred where the rule comes on."""
    over = OnStore(StoreId("broth"), True, AmountMark(units(100)), AmountMark(units(50)))
    made = cooking()
    gone = away(monkeypatch, begun(made, MixRule(over, MixId("chop"))), made)
    assert pots(gone.save) == 15 and held(gone.save, "wood") > 0
    assert len(gone.passed_over) > 5


def test_a_store_of_the_round_runs_out(monkeypatch: pytest.MonkeyPatch) -> None:
    made = cooking(cooked=pot({"roots": 3, "salt": 1}), stores=("salt",))
    gone = away(monkeypatch, begun(made, salt=20), made)
    assert held(gone.save, "salt") == 0 and pots(gone.save) == 20 and held(gone.save, "roots") > 6
    assert len(gone.passed_over) > 5


def test_a_skill_reaches_its_next_level(monkeypatch: pytest.MonkeyPatch) -> None:
    """A level makes the digging quicker, so it is in the count of pots too."""
    lift = Effect(EffectId("top"), On.TOP, "foraging", Do.ADD, Fraction(3), Per.ONCE, None, (SkillTarget(FORAGING),), (), ALWAYS, sized_hh=Fraction(1, 2))
    made = cooking(lift, dug=replace(ROOTS, skill=(Case(ALWAYS, FORAGING),)))
    gone = away(monkeypatch, begun(made), made)
    assert gone.save.economy.skills[FORAGING].work.start_value > 379, "the second of its levels is at 4 of 19 parts of half an hour"
    assert around(gone, 480)
