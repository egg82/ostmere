"""The case that a rule's second condition was asked for (SC75), on the opening's kept saves with their own limits, without the larder:
tap `smoke_catch` at or over 50% of the catch and under 10% of the smoked. Its limit is 4, so under 10% is 0.4 of a piece or less, and the
condition lets go no nearer than 1.4, a whole piece past."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardState, OnStore, ShareMark, TapRule
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SetRules
from ashfall_app.game.api import advance, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.opening.cut_in.test_ready_starts import done, kept
from tests.game.opening.player import catalogue

CATCH, SMOKED, SMOKE = StoreId("catch"), StoreId("smoked"), CardId("smoke_catch")


@pytest.fixture(scope="module", autouse=True)
def sheets() -> None:
    """Timed apart from the checks: the first to ask compiles them."""
    catalogue()


def opening(at: int, **amounts: int) -> Save:
    """The kept save of that second without the larder, with those amounts in its stores."""
    save, made = kept(at), catalogue()[0]
    economy, now = save.economy, save.economy.time
    stores = {**economy.stores, **{StoreId(s): put(units(n), now) for s, n in amounts.items()}}
    stores[SMOKED] = put(min(amount_in(economy, SMOKED), units(4)) if "smoked" not in amounts else units(amounts["smoked"]), now)
    cards = {c: s for c, s in economy.cards.items() if c != "build_larder"}
    return visit(replace(save, economy=replace(economy, stores=stores, cards=cards)), made, now, True).save


def ruled(save: Save, catch_lets: int, smoked_lets: int) -> Save:
    catch = OnStore(CATCH, True, ShareMark(5000), ShareMark(catch_lets))
    return done(save, SetRules(PLAYER, (TapRule(catch, SMOKE, OnStore(SMOKED, False, ShareMark(1000), ShareMark(smoked_lets))),)))


def jobs(save: Save) -> int:
    return save.economy.cards.get(SMOKE, CardState()).stage


def held(save: Save, store: StoreId) -> Fraction:
    return Fraction(amount_in(save.economy, store), units(1))


def test_the_limits_are_the_openings_own() -> None:
    rows = {row.store: row for row in view(opening(9200), catalogue()[0]).stores}
    assert (rows[CATCH].cap, rows[SMOKED].cap) == (units(6), units(4))


@pytest.mark.parametrize(("catch_lets", "smoked_lets", "on"), [
    (4500, 10_000, ((), (0,))), (0, 2000, ((0,), ())), (4500, 2000, ((), ()))], ids=["the catch first", "the smoked first", "both at once"])
def test_it_runs_once_and_each_lets_go_at_its_own_mark(catch_lets: int, smoked_lets: int, on: tuple[tuple[int, ...], tuple[int, ...]]) -> None:
    """Six of the catch and no smoked: a bar begins at once and takes four of them, and it pays past 1.4."""
    made, save = catalogue()[0], ruled(opening(9200, catch=6, smoked=0, damp_wood=10), catch_lets, smoked_lets)
    assert held(save, CATCH) == 2
    later = advance(save, made, save.economy.time + 600).save
    day = later.economy.days[PLAYER]
    assert (jobs(later) - jobs(save), day.on, day.and_on) == (1, *on) and held(later, SMOKED) >= Fraction(14, 10)


@pytest.mark.parametrize(("smoked", "starts"), [(Fraction(4, 10), True), (Fraction(41, 100), False)], ids=["a tenth", "over it"])
def test_under_a_tenth_of_four_is_under_half_a_piece(smoked: Fraction, starts: bool) -> None:
    save = opening(9200, catch=6, smoked=0, damp_wood=10)
    stores = {**save.economy.stores, SMOKED: put(int(smoked * units(1)), save.economy.time)}
    got = ruled(replace(save, economy=replace(save.economy, stores=stores)), 4500, 10_000)
    assert (got.economy.days[PLAYER].and_on, held(got, CATCH)) == (((0,), 2) if starts else ((), 6))


@pytest.fixture(scope="module", params=[10_000, 2000], ids=["lets go full", "lets go low"])
def in_one(request: pytest.FixtureRequest) -> tuple[Save, Save]:
    """As ruled, and an hour later in one settle."""
    save = ruled(opening(19450, catch=6, smoked=0, damp_wood=10), 4500, request.param)
    return save, advance(save, catalogue()[0], save.economy.time + HOUR).save


def test_an_hour_away_in_one_settle_is_as_in_many(in_one: tuple[Save, Save]) -> None:
    """The smoked is eaten a piece an hour, so it comes on again and a second bar is done."""
    save, one = in_one
    made, many, start = catalogue()[0], save, save.economy.time
    for at in (start + HOUR // 2, start + HOUR):
        many = advance(many, made, at).save
    assert jobs(many) - jobs(save) == 2 and many.economy == one.economy


@pytest.fixture(scope="module")
def let_go() -> tuple[Save, Save]:
    """With the marks the page makes, each lets go ten points from where it starts (ruling 680): the catch at 40%, the smoked at 20%. As
    ruled, and an hour later."""
    save = ruled(opening(19450, catch=6, smoked=0, damp_wood=10), 4000, 2000)
    return save, advance(save, catalogue()[0], save.economy.time + HOUR).save


def test_with_the_marks_the_page_makes_both_let_go_within_the_hour(let_go: tuple[Save, Save]) -> None:
    save, first = let_go
    day = first.economy.days[PLAYER]
    assert (jobs(first) - jobs(save), day.on, day.and_on) == (2, (), ())


def test_after_letting_go_it_starts_again_as_the_smoked_is_eaten_down(let_go: tuple[Save, Save]) -> None:
    """With the catch full again and one piece smoked, eaten a piece an hour: under a tenth of four within the hour, and not at once."""
    _, first = let_go
    made, start = catalogue()[0], first.economy.time
    save = replace(first, economy=replace(first.economy, stores={**first.economy.stores, CATCH: put(units(6), start), SMOKED: put(units(1), start)}))
    assert jobs(advance(save, made, start + HOUR // 4).save) == jobs(first)
    assert jobs(advance(save, made, start + HOUR).save) == jobs(first) + 1
