"""i-7's bridge is built in two stages: the first from the road's end of i-6, the second once the road's last lengths are down."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, Refusal, act, advance, new_save, visit
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.design.design_sheets import compiled
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening

BRIDGE, LAST_LENGTHS = CardId("road_bridge"), CardId("road_end_robert")
LONG = 120 * HOUR
HAND_HOUR = 3_600_000
"""What a card's work counts, as `given` to the stage that starts next."""


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return compiled()


def done(made: Catalogue, save: Save, card: str) -> Save:
    cards = {**save.economy.cards, CardId(card): CardState(stage=made.cards[CardId(card)].stages or 0)}
    return replace(save, economy=replace(save.economy, cards=cards))


@pytest.fixture(scope="module")
def before_the_road(made: Catalogue) -> Save:
    """i-7 open and Robert's way taken, with the timber and stone that the road's end and the bridge take."""
    save = past_opening(new_save(made, 1, 20 * HOUR), made)
    at = save.economy.time
    story = replace(save.story, opened=frozenset(s.id for s in made.stretches[:8]),
                    states={**save.story.states, StateId("road_way"): "robert", StateId("o_light"): "press"})
    stores = {**save.economy.stores, **{StoreId(s): Segment(at, 40 * QUANTITY_SCALE, 0, None) for s in ("poles", "stones")}}
    return advance(replace(save, story=story, economy=replace(save.economy, stores=stores)), made, at + 1).save


@pytest.fixture(scope="module")
def road_cut(made: Catalogue, before_the_road: Save) -> Save:
    """With all but an hour of the first stage, and of the road's last length, already put in, so that the test is quick."""
    save = done(made, before_the_road, "road_robert")
    cards = {**save.economy.cards, BRIDGE: CardState(given=39 * HAND_HOUR), LAST_LENGTHS: CardState(stage=1, given=37 * HAND_HOUR)}
    return advance(replace(save, economy=replace(save.economy, cards=cards)), made, save.economy.time + 1).save


def sent(made: Catalogue, save: Save, card: CardId) -> Save:
    got = act(save, made, save.economy.time + 1, Send(card, ()), save.actions)
    assert isinstance(got, Done), got
    return got.save


def on(made: Catalogue, save: Save, seconds: int) -> Save:
    return advance(save, made, save.economy.time + seconds).save


def said(made: Catalogue, save: Save) -> set[str]:
    return {str(x) for x in visit(save, made, save.economy.time + 1, True).save.story.said}


@pytest.fixture(scope="module")
def first_stage(made: Catalogue, road_cut: Save) -> Save:
    return on(made, sent(made, road_cut, BRIDGE), LONG)


def test_the_bridge_is_not_there_before_robert_s_road_is_cut(made: Catalogue, before_the_road: Save) -> None:
    got = act(before_the_road, made, before_the_road.economy.time + 1, Send(BRIDGE, ()), before_the_road.actions)
    assert isinstance(got, Refusal)


def test_the_first_stage_is_built_from_then_on_and_the_second_waits_for_the_last_lengths(made: Catalogue, first_stage: Save) -> None:
    state = first_stage.economy.cards[BRIDGE]
    assert (state.stage, state.work) == (1, None)
    heard = said(made, first_stage)
    assert "road_bridge_1" in heard and "road_bridge_2" not in heard


@pytest.fixture(scope="module")
def both_done(made: Catalogue, first_stage: Save) -> Save:
    return on(made, sent(made, first_stage, LAST_LENGTHS), LONG)


def test_the_second_stage_goes_on_once_the_last_lengths_are_down(made: Catalogue, both_done: Save) -> None:
    assert [both_done.economy.cards[c].stage for c in (LAST_LENGTHS, BRIDGE)] == [2, 2]
    assert "road_bridge_2" in said(made, both_done)


@pytest.fixture(scope="module")
def under_way(made: Catalogue, road_cut: Save) -> Save:
    return sent(made, sent(made, road_cut, BRIDGE), LAST_LENGTHS)


def short_ones(made: Catalogue, save: Save, times: int) -> Save:
    for _ in range(times):
        save = on(made, save, LONG // 30)
    return save


@pytest.fixture(scope="module")
def in_one(made: Catalogue, under_way: Save) -> Save:
    return on(made, under_way, LONG)


@pytest.fixture(scope="module")
def half_of_the_short_ones(made: Catalogue, under_way: Save) -> Save:
    return short_ones(made, under_way, 15)


@pytest.fixture(scope="module")
def in_thirty(made: Catalogue, half_of_the_short_ones: Save) -> Save:
    return short_ones(made, half_of_the_short_ones, 15)


def test_one_absence_over_both_stages_is_thirty_short_ones(in_one: Save, in_thirty: Save) -> None:
    assert in_one.economy.cards[BRIDGE].stage == 2
    assert (in_thirty.economy, in_thirty.story) == (in_one.economy, in_one.story)


def test_t13_comes_at_the_next_look(made: Catalogue, road_cut: Save) -> None:
    at = road_cut.economy.time
    seen = {b.id: Since(0, 1) for b in made.beats.values() if b.stretch in road_cut.story.opened and b.id != BeatId("T13")}
    looked = visit(replace(road_cut, story=replace(road_cut.story, seen=seen)), made, at + HOUR, True).save
    assert "T13" in {str(x) for x in looked.story.seen} | {str(x.beat) for x in (*looked.story.unshown, *looked.story.landed)}
