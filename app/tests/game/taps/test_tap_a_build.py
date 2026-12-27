"""869, 898: after the opening a tap on a staged job gives it the player's hands for one step of its stage. The step and a round are finished
before any later tap, and what is done stays done."""
from dataclasses import replace
from functools import reduce

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import CrewTarget
from ashfall_app.design.ids import PLAYER, CrewId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import CardShare, CardState, QueuedRun, QueuedTap, Trip
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix, Send, SetQueue, Why
from ashfall_app.game.api import act, advance, new_save, view
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.views.choices import CardView
from ashfall_app.game.work import Queueing
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made as whole

__all__ = ["whole"]
BUILDS = ("clay_hearth", "field_track", "larder_floor", "rack_roof", "watch_fire", "pick_bloom", "wall_gap", "wall_stream", "wall_ridge", "wall_gate", "steep_roofs", "high_fires")
WOOD, SNARES, MIX = CardId("cut_wood"), CardId("walk_snares"), MixId("m")


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    """The real catalogue, with every staged job of i-1 to i-3 that has work in it open."""
    names = [CardId(c) for c in (*BUILDS, WOOD, SNARES)]
    return replace(whole, cards={**whole.cards, **{c: replace(whole.cards[c], when=ALWAYS, needs={}, full_heat=False) for c in names}})


@pytest.fixture(scope="module")
def town(made: Catalogue) -> Save:
    """Just past the opening, with a mix of two jobs on and all that any of them asks for."""
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    asked = {s for c in BUILDS for case in made.cards[CardId(c)].inputs for s in case.value if s in made.stores}
    economy = replace(save.economy, stores={**save.economy.stores, **{s: put((200 if s == "stones" else 60) * ONE, save.economy.time) for s in asked}},
                      tallies={**save.economy.tallies, f"by_hand:{WOOD}": 4})
    parts = tuple(CardShare(c, 5_000) for c in (WOOD, CardId("dig_roots")))
    return reduce(lambda at, action: did(at, made, action), (SaveMix(MIX, parts, "m"), RunMix(PLAYER, MIX)), replace(save, economy=economy))


def did(save: Save, made: Catalogue, action: Action) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert not isinstance(got, Refusal), (action, got)
    return got.save


def refused(save: Save, made: Catalogue, action: Action) -> Refusal:
    got = act(save, made, save.economy.time, action, save.actions)
    assert isinstance(got, Refusal), action
    return got


def on(save: Save, made: Catalogue, seconds: int) -> Save:
    return advance(save, made, save.economy.time + seconds).save


def seen(save: Save, made: Catalogue, card: str) -> CardView:
    return next(c for c in view(save, made).cards if c.card == card)


def hands(save: Save) -> CardId | None:
    return save.economy.days[PLAYER].tap


def round_of(save: Save, card: CardId) -> SetQueue:
    return SetQueue((QueuedRun(card), *save.economy.orders.queue), tapped=True)


def test_these_are_all_of_them(made: Catalogue) -> None:
    late = {c.id: c.doer.crew for c in made.cards.values() if c.stretch in ("i-1", "i-2", "i-3") and c.stages is not None and isinstance(c.doer, ByCrew)}
    assert {*BUILDS} <= {*late}
    assert {c for c, crew in late.items() if crew is None and any(case.value for case in made.cards[c].work_hh)} <= {*BUILDS}


@pytest.mark.parametrize("card", BUILDS)
def test_one_tap_is_one_step_and_the_mix_goes_on(town: Save, made: Catalogue, card: str) -> None:
    ident = CardId(card)
    before = seen(town, made, card)
    assert before.one_tap is not None and before.lacks is None and before.tap_takes and before.steps
    begun = did(town, made, Send(ident, ()))
    assert hands(begun) == ident and seen(begun, made, card).ready_at is not None
    many = begun
    for n in range(1, 4):
        many = advance(many, made, begun.economy.time + before.tap_takes * n // 3).save
    one = advance(begun, made, begun.economy.time + before.tap_takes).save
    assert one.economy == many.economy and hands(one) is None, "the step ends when the tile said, or sooner with others there"
    assert view(one, made).days[0].running == MIX
    assert state_of(one.economy, ident).stage == (before.steps == 1)
    later = on(one, made, 5)
    assert hands(later) is None and state_of(later.economy, ident).tapped, "a stage that begins by itself takes no hands"


def test_the_next_tap_goes_on_where_the_last_step_ended(town: Save, made: Catalogue) -> None:
    track = CardId("field_track")
    lasts = seen(town, made, track).tap_takes
    assert lasts is not None
    after = on(did(town, made, Send(track, ())), made, lasts)
    done = state_of(after.economy, track).work
    assert hands(after) is None and done is not None and done.start_value > 0
    assert state_of(on(after, made, 400).economy, track).work == done, "nobody else is on it"
    idle = seen(decode(encode(after)), made, track)
    assert idle.one_tap is not None and idle.nobody_on
    held = {s: amount_in(after.economy, s) for s in after.economy.stores}
    back = did(after, made, Send(track, ()))
    assert hands(back) == track and held == {s: amount_in(back.economy, s) for s in back.economy.stores}, "nothing is paid again"


def test_a_short_round_keeps_the_hands_from_a_build(town: Save, made: Catalogue) -> None:
    wood, track = did(town, made, round_of(town, WOOD)), CardId("field_track")
    lacks = seen(wood, made, track).lacks
    assert lacks and lacks.why is Why.BUSY and lacks.card == WOOD
    after = did(wood, made, Send(track, ()))
    assert hands(after) == WOOD and after.economy.orders.queue == (*wood.economy.orders.queue, QueuedTap(track, taps=1))


def test_a_dry_store_and_a_trip_refuse_it(town: Save, made: Catalogue) -> None:
    track = CardId("field_track")
    price = [s for case in made.cards[track].inputs for s, n in case.value.items() if n and s in made.stores]
    dry = replace(town, economy=replace(town.economy, stores={**town.economy.stores, **{s: put(0, town.economy.time) for s in price}}))
    no = refused(dry, made, Send(track, ()))
    assert no.why is Why.SHORT and {s for s, _ in no.short} == {*price}
    assert seen(dry, made, track).one_tap is None
    trip = next(c.id for c in made.cards.values() if not isinstance(c.doer, ByCrew) and not c.at_share)
    out = CardState(trip=Trip((PLAYER,), (), town.economy.time, town.economy.time + HOUR, {}))
    gone = replace(town, economy=replace(town.economy, cards={**town.economy.cards, trip: out}))
    assert refused(gone, made, Send(track, ())).people == ((PLAYER, trip),)


def test_a_crews_job_is_begun_without_the_players_hands(town: Save, made: Catalogue) -> None:
    """No job of act I is a crew's alone since 122a, so one is given to the crew of the hearth."""
    card = made.cards[CardId("clay_hearth")]
    assert isinstance(card.doer, ByCrew)
    theirs = replace(made, cards={**made.cards, card.id: replace(card, doer=replace(card.doer, crew=CrewTarget(CrewId("hearth"))))})
    assert hands(did(town, theirs, Send(card.id, ()))) is None and hands(did(town, made, Send(card.id, ()))) == card.id


@pytest.fixture(scope="module")
def tiles(town: Save, made: Catalogue) -> list[tuple[Save, CardView]]:
    """What a tap runs, before the short first rounds, and again with a stage begun."""
    fresh = replace(town, economy=replace(town.economy, tallies={k: n for k, n in town.economy.tallies.items() if not k.startswith("by_hand:")}))
    lasts = seen(town, made, "field_track").tap_takes
    assert lasts is not None
    half = on(did(town, made, Send(CardId("field_track"), ())), made, lasts)
    assert hands(half) is None
    ready = [(fresh, tile) for tile in view(fresh, made).cards if tile.tap_takes is not None and not tile.lacks]
    return ready + [(half, seen(half, made, "field_track"))]


def test_the_tiles_that_say_a_time(tiles: list[tuple[Save, CardView]]) -> None:
    said = {tile.card: tile.tap_takes for _, tile in reversed(tiles)}
    assert said[WOOD] == 20 and (said[SNARES] or 0) >= 3000 and {*BUILDS} <= {*said}


@pytest.mark.parametrize("part", range(4))
def test_the_time_on_a_tile_is_the_time_the_tap_takes(part: int, tiles: list[tuple[Save, CardView]], made: Catalogue) -> None:
    """869, 3: of each everyday tile that a tap runs, and of each step of a staged job. Others who are on it only make that end sooner (888)."""
    assert len(tiles) > 12
    for save, tile in tiles[part::4]:
        assert tile.tap_takes is not None
        begun = did(save, made, round_of(save, tile.card) if tile.queue_as is Queueing.RUN else Send(tile.card, ()))
        end = save.economy.time + tile.tap_takes
        if tile.steps is None:
            ends = seen(begun, made, tile.card).ready_at
            assert ends is not None and abs(ends - end) <= 1, tile.card
        else:
            assert hands(begun) == tile.card and hands(advance(begun, made, end + 1).save) is None, tile.card
