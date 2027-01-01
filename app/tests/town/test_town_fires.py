"""A fire that is out is drawn out (ruling 550): a record says whose fire it draws, and the economy says which fires are out."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import On
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.game.drawn import Layer
from ashfall_app.game.town.figures import layers_of, states_of, unlit_of
from ashfall_app.game.town.now import Now, now_of
from ashfall_app.game.town.pieces import drawn_as, fire_of
from ashfall_app.story.steps import begin
from tests.design.design_sheets import compiled
from tests.economy.small import begun, rate, small
from tests.economy.towns import holding
from tests.town.sheets import file, look, shows, spot, thing, town

ONE, TWO = "i-1/r_one", "i-1/r_two"
"""The second burns only once `second` is done."""


def camp() -> Catalogue:
    """A pit that is the first fire's, the light that both throw, and a rack that is the second's."""
    return town(spots=[spot("yard", 1, (40, 60))], rates={ONE: ALWAYS, TWO: Atom(Fact.DONE, "second")},
                scene=[thing("glow", "yard", fire_of=[ONE, TWO]), thing("pit", "yard", fire_of=[ONE]), thing("rack", "yard", fire_of=[TWO])],
                scenes=[shows("i-1/glow", "warm", "warm") | {"layer": "light"},
                        shows("i-1/pit", "lit", "lit") | {"unlit": {"lit": "laid"}},
                        shows("i-1/rack", "smoking", "smoking") | {"unlit": {"smoking": "bare"}}], files=[file("pit", "lit", "lit", flames="up")])


def seen(out: tuple[str, ...], second: bool) -> set[tuple[str, str | None]]:
    got = look(camp(), now=Now(out=out), done__second=second)
    assert got is not None
    return {(p.piece, p.state) for p in got.pieces}


LIT = {("pit", "lit"), ("pit", "up"), ("glow", "warm"), ("rack", "smoking")}


def test_one_fire_out_is_drawn_unlit_and_its_light_not_at_all():
    assert seen((), False) == LIT
    assert seen((ONE,), False) == {("pit", "laid"), ("rack", "smoking")}


def test_both_fires_out_take_the_light_with_them():
    assert seen((ONE, TWO), True) == {("pit", "laid"), ("rack", "bare")}


def test_with_one_of_two_out_the_light_stays_whole():
    assert seen((ONE,), True) == {("pit", "laid"), ("glow", "warm"), ("rack", "smoking")}
    assert seen((TWO,), True) == {("pit", "lit"), ("pit", "up"), ("glow", "warm"), ("rack", "bare")}


def test_a_record_none_of_whose_rates_holds_is_drawn_as_usual():
    assert seen((TWO,), False) == LIT


def test_a_fire_lit_again_is_drawn_lit():
    assert seen((ONE, TWO), True) != seen((), True) == LIT


def test_a_rate_that_the_sheets_dont_have_is_refused():
    with pytest.raises(AssertionError, match="no rate i-1/r_none"):
        town(spots=[spot("yard", 1, (40, 60))], scene=[thing("pit", "yard", fire_of=["i-1/r_none"])])


def test_the_picture_is_told_which_fires_are_out_as_the_economy_has_them():
    name = "i-1/r_one"
    wood = StateDef(StateId("wood_out"), StateKind.FLAG, (), None, None, measured=True,
                    goes_out=(Case(ALWAYS, (EffectId(name),)),))
    made = replace(small(rate(name, On.NEED, "dry_wood", 1)), states={wood.id: wood})
    for there, out in ((0, {name}), (5, set[str]())):
        loop = begun(holding(dry_wood=there), made)
        assert set(now_of(made, begin(made), loop.now()).out) == out


def test_every_real_record_with_a_fire_has_an_unlit_state_or_is_only_a_light():
    screens = compiled().screens
    scene, rows = [s for s in screens if s.kind == "scene"], [s for s in screens if s.kind == "scenes"]
    states, layers, unlit = states_of(rows), layers_of(rows), unlit_of(rows)
    fires = [r for r in drawn_as(scene, rows) if fire_of(r)]
    without: list[str] = []
    for record in fires:
        if set(layers.get(record.id, ())) & {Layer.LIGHT, Layer.GROUND_LIGHT} or not record.fields.get("piece"):
            continue
        own = {key: cases for (ident, key), cases in states.items() if ident == record.id}
        shown = {case.value for cases in own.values() for case in cases}
        without += [record.id] if not own else sorted(f"{record.id} {state}" for state in shown - {None} if (record.id, state) not in unlit)
    assert fires and without == []
