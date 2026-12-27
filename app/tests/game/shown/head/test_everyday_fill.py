"""851: the bar of an everyday job goes at the job's own pace, and stands where the store is between two whole ones."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.loads.lying import count_of
from ashfall_app.economy.state import CardShare
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import StartShare
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.screen import StoreView, View
from tests.game.test_start_share import BEFORE, MAIN, card, did, later, offered
from tests.story.conftest import made
from tests.game.joined import done_work

__all__ = ["made", "offered"]

# cut_wood is in the mix, walk_snares alone moves the meat, nobody works cut_poles, and drying_wall works by itself on what cut_wood brings
CUT, SNARES, POLES, WALL = CardId("cut_wood"), CardId("walk_snares"), CardId("cut_poles"), CardId("drying_wall")


def holding(save: Save, store: str, items: float) -> Save:
    held = {**save.economy.stores, StoreId(store): put(int(items * QUANTITY_SCALE), save.economy.time)}
    return replace(save, economy=replace(save.economy, stores=held))


def row(shown: View, store: str) -> StoreView:
    return next(s for s in shown.stores if s.store == store)


@pytest.fixture(scope="module")
def cutting(offered: Save, made: Catalogue) -> Save:
    """There is room for what the jobs bring and for what the wall dries, and the short first rounds (863) are behind."""
    past = replace(offered, economy=replace(offered.economy, tallies={**offered.economy.tallies, f"by_hand:{CUT}": 4}))
    return later(holding(holding(holding(past, "damp_wood", 12.25), "dry_wood", 1.5), "meat", 7.25), made, 1)


@pytest.fixture(scope="module")
def shown(cutting: Save, made: Catalogue) -> View:
    return view(cutting, made)


def filled(shown: View, job: CardId) -> Segment:
    bar = card(shown, job).fill
    assert bar is not None
    return bar


def test_a_job_of_the_mix_fills_at_its_own_pace_from_where_the_store_stands(shown: View) -> None:
    bar, store = filled(shown, SNARES), row(shown, "meat")
    assert store.now is not None
    assert (bar.start, bar.start_value) == (shown.at, store.now.start_value % QUANTITY_SCALE)
    assert bar.rate == dict(store.sources)[str(SNARES)] > 0


def test_the_players_round_goes_on_from_one_view_to_the_next(cutting: Save, shown: View, made: Catalogue) -> None:
    """854: their own hands' round, which the wall that draws on the store does not move."""
    one = filled(shown, CUT)
    assert one.rate > 0
    two = filled(view(later(cutting, made, 10), made), CUT)
    assert (two.start_value - one.start_value - 10 * one.rate) % QUANTITY_SCALE == 0


def loaded(save: Save, made: Catalogue) -> Save:
    """A load of three lies on the wall."""
    economy = save.economy
    lying = {count_of(made.cards[WALL]): Segment(economy.time, 3 * QUANTITY_SCALE, 0)}
    return replace(save, economy=replace(economy, stores={**economy.stores, **lying}))


def test_a_job_whose_store_something_else_takes_from_goes_by_the_clock(cutting: Save, made: Catalogue) -> None:
    """The wall's bar is its load's, while another line draws on what it dries."""
    wall, poles = made.cards[WALL], made.cards[POLES]
    assert wall.standing is not None and poles.standing is not None
    takes = tuple((store, wall.standing.makes[0][1]) for store, _ in wall.standing.makes[:1])
    taker = replace(poles, when=wall.when, needs={}, standing=replace(poles.standing, takes=takes, by_itself=wall.standing.by_itself))
    made = replace(made, cards={**made.cards, POLES: taker})
    drawn = later(loaded(cutting, made), made, 1)
    one, store = filled(view(drawn, made), WALL), row(view(drawn, made), "dry_wood")
    into = dict(store.sources)[str(WALL)]
    assert store.now is not None and into > store.now.rate and one.rate == pytest.approx(into / 3, abs=1)   # of a load of three
    two = filled(view(later(drawn, made, 10), made), WALL)
    assert (two.start_value - one.start_value - 10 * one.rate) % QUANTITY_SCALE == 0


def test_a_job_of_the_mix_fills_with_the_round_that_the_players_hands_are_on(shown: View) -> None:
    """854: a tap's bar and the mix's are one, so it is the round and no more where the store stands."""
    bar, job = filled(shown, CUT), card(shown, CUT)
    done = done_work(job)
    assert done is not None and job.ready_at is not None and bar.start == shown.at and bar.rate > 0
    assert abs(bar.start_value - done * QUANTITY_SCALE // job.work) <= QUANTITY_SCALE // job.work
    assert abs(bar.start_value + bar.rate * (job.ready_at - shown.at) - QUANTITY_SCALE) <= bar.rate


def test_the_store_has_gone_up_by_one_as_the_bar_is_full(cutting: Save, shown: View, made: Catalogue) -> None:
    bar, store = filled(shown, SNARES), row(shown, "meat")
    assert store.now is not None and store.now.rate == bar.rate   # nothing else moves it in this town
    full = -(-(QUANTITY_SCALE - bar.start_value) // bar.rate)
    after = row(view(later(cutting, made, full), made), "meat").now
    assert after is not None and after.start_value // QUANTITY_SCALE == store.now.start_value // QUANTITY_SCALE + 1


def test_background_work_fills_while_a_load_lies_on_it(cutting: Save, shown: View, made: Catalogue) -> None:
    assert card(shown, WALL).fill is None
    assert filled(view(later(loaded(cutting, made), made, 1), made), WALL).rate > 0


def test_it_stands_empty_with_nobody_on_it(shown: View) -> None:
    assert card(shown, POLES).fill is None


def test_it_stands_empty_with_its_store_full(cutting: Save, made: Catalogue) -> None:
    store = row(view(cutting, made), "meat")
    assert store.cap is not None
    assert card(view(later(holding(cutting, "meat", store.cap / QUANTITY_SCALE), made, 1), made), SNARES).fill is None


def test_it_stands_empty_with_the_store_it_takes_from_dry(cutting: Save, made: Catalogue) -> None:
    wall = made.cards[WALL]
    assert wall.standing is not None
    takes = tuple((StoreId("smoked_strips"), n) for _, n in wall.standing.takes)
    made = replace(made, cards={**made.cards, WALL: replace(wall, standing=replace(wall.standing, takes=takes))})
    assert card(view(later(holding(cutting, "smoked_strips", 0), made, 1), made), WALL).fill is None


ROUNDS = CardId("hand_on_stone")


@pytest.fixture(scope="module")
def rounds(cutting: Save, made: Catalogue) -> tuple[Save, Catalogue]:
    """A job in rounds with half the day, shown in this town as cut_wood is."""
    made = replace(made, cards={**made.cards, ROUNDS: replace(made.cards[ROUNDS], when=made.cards[CUT].when)})
    parts = (*BEFORE[:1], replace(BEFORE[1], share_bp=1_000), BEFORE[2], CardShare(ROUNDS, 5_000))
    return later(did(cutting, made, StartShare(ROUNDS, MAIN, parts)), made, 600), made


def test_a_job_in_rounds_fills_once_a_round(rounds: tuple[Save, Catalogue]) -> None:
    before, made = rounds
    one, two = filled(view(before, made), ROUNDS), filled(view(later(before, made, 600), made), ROUNDS)
    assert 0 <= one.start_value < QUANTITY_SCALE and one.rate > 0
    assert (two.start_value - one.start_value - 600 * one.rate) % QUANTITY_SCALE <= 1_200
