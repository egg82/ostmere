"""A rule that waits on two things (SC75): it holds while both do, and each comes on and lets go at its own two marks. The sheets' own
opening, with a card that turns one store into another, over a mark of the first and under a mark of the second."""
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardState, Economy, OnStore, ShareMark, TapRule
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SetRules
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import DAY, rate
from tests.game.opening.player import begun, catalogue

CATCH, SMOKED, SMOKE = StoreId("catch"), StoreId("smoked"), CardId("smoke_catch")
ROOM = 40
"""Of both stores, so that a share is more than one bar of the card."""


@pytest.fixture(scope="module")
def made() -> Catalogue:
    """The one store fills by itself and the other is eaten, so that a day brings both back to where they come on."""
    got = catalogue()[0]
    caps = {e.id: replace(e, amount=Fraction(ROOM)) for e in got.effects.values() if e.id in ("i-0/cap_catch", "i-0/cap_smoked")}
    assert len(caps) == 2
    more = [rate("comes", On.STORE, CATCH, 3), rate("goes", On.STORE, SMOKED, -2), rate("dries", On.STORE, "damp_wood", 9),
            rate("room", On.CAP, "damp_wood", 400, Per.STANDING, Do.SET)]
    return replace(got, effects={**got.effects, **caps, **{e.id: e for e in more}})


def ruled(made: Catalogue, catch_until: int, smoked_until: int) -> Save:
    """At or over 50% of the one until `catch_until`, and under 10% of the other until `smoked_until`."""
    save = begun(made).save
    now = save.economy
    stores = {**now.stores, **{StoreId(s): put(units(n), now.time) for s, n in (("catch", 40), ("smoked", 0), ("damp_wood", 90))}}
    save = replace(save, economy=replace(now, stores=stores, cards={**now.cards, CardId("build_smoke_rack"): CardState(stage=1)}))
    rule = TapRule(OnStore(CATCH, True, ShareMark(5000), ShareMark(catch_until)), SMOKE, OnStore(SMOKED, False, ShareMark(1000), ShareMark(smoked_until)))
    got = act(save, made, now.time, SetRules(PLAYER, (rule,)), save.actions)
    assert isinstance(got, Done), got
    return got.save


def held(save: Save) -> tuple[Fraction, Fraction]:
    return Fraction(amount_in(save.economy, CATCH), units(1)), Fraction(amount_in(save.economy, SMOKED), units(1))


def away(save: Save, made: Catalogue, at: int) -> Save:
    return advance(save, made, at).save


def looking(save: Save, made: Catalogue, at: int) -> Save:
    return visit(save, made, at, True).save


def bars(save: Save) -> tuple[int, int]:
    """How many of the card have begun, and how many are done."""
    state = save.economy.cards.get(SMOKE, CardState())
    return state.stage + (state.work is not None), state.stage


ROWS, IDS = [(2000, 9000, 9), (1000, 2100, 5)], ["the catch first", "the smoked first"]
FIRST = pytest.mark.parametrize(("catch_until", "smoked_until", "done"), ROWS, ids=IDS)


@FIRST
@pytest.mark.parametrize("step", [away, looking])
def test_the_first_to_let_go_ends_it(made: Catalogue, catch_until: int, smoked_until: int, done: int, step: Callable[[Save, Catalogue, int], Save]) -> None:
    """Each bar of 80 seconds takes four of the one and gives two of the other. Within the quarter hour next to nothing else moves them."""
    save = ruled(made, catch_until, smoked_until)
    later = step(save, made, save.economy.time + 1000)
    assert view(later, made).days[0].holding == () and bars(later) == (done, done)
    catch, smoked = held(later)
    assert abs(catch - (ROOM - 4 * done)) <= 1 and abs(smoked - 2 * done) <= 1


Day = tuple[int, int, int, list[Save]]


@pytest.fixture(scope="module", params=ROWS, ids=IDS)
def half_hours(made: Catalogue, request: pytest.FixtureRequest) -> Day:
    """The two marks to let go at, the bars of the first run, and the save as ruled and at each half hour of a day."""
    catch_until, smoked_until, done = request.param
    saves = [ruled(made, catch_until, smoked_until)]
    start = saves[0].economy.time
    for at in range(start + 1800, start + DAY + 1, 1800):
        saves.append(away(saves[-1], made, at))
    return catch_until, smoked_until, done, saves


def test_a_day_away_goes_by_each_ones_own_marks(half_hours: Day) -> None:
    """A bar takes its catch as it begins, so what the store held as the rule came on is what it holds with that put back."""
    catch_until, smoked_until, done, saves = half_hours
    start, catch, smoked, had = saves[0].economy.time, True, True, bars(saves[0])
    for looked in saves[1:]:
        (there, over), (begun_now, done_now) = held(looked), bars(looked)
        most, least = there + 4 * (begun_now - had[0]), over - 2 * (done_now - had[1])
        catch = (catch or most * 10_000 >= 5000 * ROOM) and there * 10_000 > catch_until * ROOM
        smoked = (smoked or least * 10_000 <= 1000 * ROOM) and over * 10_000 < smoked_until * ROOM
        assert (day := looked.economy.days[PLAYER]).on + day.and_on == (0,) * (catch + smoked), (looked.economy.time - start, there, over)
        had = begun_now, done_now
    assert bars(saves[-1])[1] > done, "it came on again"


def test_a_day_away_is_as_one_with_looks(made: Catalogue, half_hours: Day) -> None:
    saves = half_hours[3]
    looked, alone = saves[-1].economy, away(saves[0], made, saves[0].economy.time + DAY).economy
    assert [name for name in Economy.__dataclass_fields__ if getattr(looked, name) != getattr(alone, name)] == []
