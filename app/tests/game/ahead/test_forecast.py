"""EN54: when each open goal lands and which store holds it back. The time shown is the time it lands."""
from fractions import Fraction

import pytest

from ashfall_app.design.ids import PLAYER, BeatId
from ashfall_app.economy.state import CardShare
from ashfall_app.economy.steps import Forecast
from ashfall_app.engine.core.ids import AnswerId, CardId, MixId, OfferId, StoreId
from ashfall_app.game.actions import Action, GiveAnswer, Refusal, RunMix, SaveMix, SceneShown, Why
from ashfall_app.game.api import advance, attempt, forecast
from ashfall_app.game.save import Save, encode
from tests.economy.small import DAY, HOUR, line
from tests.game.joined import book, start

ORE, WOOD, WALLS = StoreId("ore"), StoreId("dry_wood"), CardId("wall")
DIG = line("quarry", {"ore": 1})
MADE = book(DIG)
DIGS: tuple[Action, ...] = (SaveMix(MixId("m"), (CardShare(DIG.id, 10_000),), "Digging"), RunMix(PLAYER, MixId("m")))


def seen(save: Save, until: int = DAY, trying: tuple[Action, ...] = ()) -> Forecast:
    got = forecast(save, MADE, until, trying)
    assert isinstance(got, Forecast)
    return got


def lands(got: Forecast, card: CardId = WALLS) -> tuple[int | None, StoreId | None]:
    return next((x.at, x.short_of) for x in got.landings if x.card == card)


def first_done(save: Save, to: int) -> int:
    return next(f.at for f in advance(save, MADE, to).finished if f.card == WALLS)


def test_the_time_shown_is_the_time_it_lands_and_the_store_is_the_one_it_waits_for() -> None:
    """Two ore at one an hour, then three hours' work."""
    alone = book()
    save = start(alone)
    got = forecast(save, alone, DAY)
    assert isinstance(got, Forecast) and lands(got) == (5 * HOUR, ORE)
    assert [f.at for f in advance(save, alone, 5 * HOUR).finished] == [5 * HOUR]
    assert not advance(save, alone, 5 * HOUR - 1).finished


def test_what_is_tried_moves_the_landing_to_where_it_then_lands_and_leaves_the_save_alone() -> None:
    save, kept = start(MADE), encode(start(MADE))
    (at, _), (untried, _) = lands(seen(save, trying=DIGS)), lands(seen(save))
    assert at is not None and untried == first_done(save, DAY) and untried is not None and at < untried and encode(save) == kept
    copy = attempt(save, MADE, DIGS)
    assert isinstance(copy, Save) and first_done(copy, DAY) == at and copy.actions == save.actions


def test_past_what_was_looked_at_it_says_nothing() -> None:
    got = seen(start(MADE), until=4 * HOUR)
    assert (got.until, lands(got)) == (4 * HOUR, (None, ORE))


def test_a_stop_ends_it_early_and_it_says_how_far_it_came() -> None:
    save, asked = start(MADE), [0]

    def stop() -> bool:
        asked[0] += 1
        return True

    got = forecast(save, MADE, 30 * DAY, stop=stop)
    assert isinstance(got, Forecast) and asked == [1] and save.economy.time < got.until < 30 * DAY


def test_a_store_runs_out_when_it_says() -> None:
    """Three hours' wood at one an hour."""
    save = start(MADE)
    got = seen(save)
    assert got.empties[WOOD] == 3 * HOUR and got.rates[WOOD] == Fraction(-1)
    for at, left in ((3 * HOUR - 1, True), (3 * HOUR, False)):
        assert bool(advance(save, MADE, at).save.economy.stores[WOOD].start_value) is left


@pytest.mark.parametrize("asked", [GiveAnswer(OfferId("ask"), AnswerId("yes")), SceneShown(BeatId("built_scene"))])
def test_no_answer_and_no_scene_can_be_tried(asked: Action) -> None:
    assert forecast(start(MADE), MADE, DAY, (asked,)) == Refusal(Why.NOT_OFFERED)
