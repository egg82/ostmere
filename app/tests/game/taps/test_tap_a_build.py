"""869: after the opening a tap on a staged job gives it the player's hands for one stage, as in the opening. Any later tap takes them, from
a round of an hour or more too, and what is done stays done."""
from dataclasses import replace
from functools import reduce

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import CardShare, CardState, QueuedRun, Trip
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
BUILDS = ("field_track", "larder_floor", "rack_roof", "watch_fire", "pick_bloom", "wall_gap", "wall_stream", "wall_ridge", "wall_gate", "steep_roofs")
CREWS = "clay_hearth"
WOOD, SNARES, MIX = CardId("cut_wood"), CardId("walk_snares"), MixId("m")


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    """The real catalogue, with every staged job of i-1 to i-3 that has work in it open."""
    names = [CardId(c) for c in (*BUILDS, CREWS, WOOD, SNARES)]
    return replace(whole, cards={**whole.cards, **{c: replace(whole.cards[c], when=ALWAYS, needs={}, full_heat=False) for c in names}})


@pytest.fixture(scope="module")
def town(made: Catalogue) -> Save:
    """Just past the opening, with a mix of two jobs on and all that any of them asks for."""
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    asked = {s for c in (*BUILDS, CREWS) for case in made.cards[CardId(c)].inputs for s in case.value if s in made.stores}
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
def test_one_tap_is_one_stage_and_the_mix_goes_on(town: Save, made: Catalogue, card: str) -> None:
    ident = CardId(card)
    before = seen(town, made, card)
    assert before.one_tap is not None and before.lacks is None
    begun = did(town, made, Send(ident, ()))
    now = seen(begun, made, card)
    assert hands(begun) == ident and now.ready_at is not None
    many, step = begun, now.ready_at - begun.economy.time
    parts = 30 if card == "watch_fire" else 3
    for n in range(1, parts + 1):
        many = advance(many, made, begun.economy.time + step * n // parts).save
    one = advance(begun, made, now.ready_at).save
    assert one.economy == many.economy or (one.economy.cards == many.economy.cards and hands(one) == hands(many))
    assert state_of(one.economy, ident).stage == 1 and hands(one) is None, "the bar ends when it said"
    assert view(one, made).days[0].running == MIX
    later = on(one, made, 5)
    assert hands(later) is None and state_of(later.economy, ident).tapped, "a stage that begins by itself takes no hands"


def test_the_hands_leave_it_for_a_later_tap_and_come_back(town: Save, made: Catalogue) -> None:
    track = CardId("field_track")
    half = on(did(town, made, Send(track, ())), made, 1800)
    away = did(half, made, round_of(half, WOOD))
    done = state_of(half.economy, track).work
    assert hands(away) == WOOD and done is not None and done.start_value > 0
    assert state_of(away.economy, track).work == done and state_of(away.economy, track).tapped
    after = on(away, made, 400)
    assert hands(after) is None and state_of(after.economy, track).work == done, "nobody else is on it"
    assert not any(getattr(e, "card", None) == track for e in after.economy.orders.queue)
    idle = seen(decode(encode(after)), made, track)
    assert idle.one_tap is not None and idle.nobody_on
    wood = {s: amount_in(after.economy, s) for s in after.economy.stores}
    back = did(after, made, Send(track, ()))
    assert hands(back) == track and wood == {s: amount_in(back.economy, s) for s in back.economy.stores}, "nothing is paid again"
    ends = seen(back, made, track).ready_at
    whole = seen(did(town, made, Send(track, ())), made, track).ready_at
    assert ends is not None and whole is not None and abs((ends - back.economy.time) + 1800 - (whole - town.economy.time)) < 60


def test_a_build_takes_them_from_another_build(town: Save, made: Catalogue) -> None:
    save = did(did(town, made, Send(CardId("field_track"), ())), made, Send(CardId("watch_fire"), ()))
    assert hands(save) == "watch_fire" and state_of(save.economy, CardId("field_track")).tapped


def test_a_short_round_keeps_them_and_a_long_one_does_not(town: Save, made: Catalogue) -> None:
    wood = did(town, made, round_of(town, WOOD))
    no = refused(wood, made, Send(CardId("field_track"), ()))
    assert no.why is Why.BUSY and no.card == WOOD
    snares = on(did(town, made, round_of(town, SNARES)), made, 1200)
    assert hands(snares) == SNARES
    for action in (Send(CardId("field_track"), ()), round_of(snares, WOOD)):
        save = did(snares, made, action)
        assert hands(save) != SNARES and save.economy.days[PLAYER].bars[SNARES] > 0
    rest = on(save, made, 400)
    assert hands(rest) is None, "it waits for its next tap"
    again = did(rest, made, round_of(rest, SNARES))
    ends = seen(again, made, SNARES).ready_at
    first = seen(did(town, made, round_of(town, SNARES)), made, SNARES).ready_at
    assert ends is not None and first is not None and abs(ends - again.economy.time + 1200 - (first - town.economy.time)) < 60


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
    card = made.cards[CardId(CREWS)]
    assert hands(did(town, made, Send(card.id, ()))) is None


@pytest.fixture(scope="module")
def tiles(town: Save, made: Catalogue) -> list[tuple[Save, CardView]]:
    """What a tap runs, before the short first rounds, and again with a stage and a round half done."""
    fresh = replace(town, economy=replace(town.economy, tallies={k: n for k, n in town.economy.tallies.items() if not k.startswith("by_hand:")}))
    half = on(did(town, made, round_of(town, SNARES)), made, 1200)
    half = on(did(half, made, Send(CardId("field_track"), ())), made, 1800)
    half = on(did(half, made, round_of(half, WOOD)), made, 400)
    assert hands(half) is None
    ready = [(fresh, tile) for tile in view(fresh, made).cards if tile.tap_takes is not None and not tile.lacks]
    return ready + [(half, seen(half, made, name)) for name in ("field_track", SNARES)]


def test_the_tiles_that_say_a_time(tiles: list[tuple[Save, CardView]]) -> None:
    said = {tile.card: tile.tap_takes for _, tile in reversed(tiles)}
    assert said[WOOD] == 20 and (said[SNARES] or 0) >= 3000 and {*BUILDS} <= {*said}


@pytest.mark.parametrize("part", range(4))
def test_the_time_on_a_tile_is_the_time_the_tap_takes(part: int, tiles: list[tuple[Save, CardView]], made: Catalogue) -> None:
    """869, 3: of each everyday tile that a tap runs, and of each staged job."""
    assert len(tiles) > 12
    for save, tile in tiles[part::4]:
        ends = seen(did(save, made, round_of(save, tile.card) if tile.queue_as is Queueing.RUN else Send(tile.card, ())), made, tile.card).ready_at
        assert ends is not None and tile.tap_takes is not None
        lasts = ends - save.economy.time
        joined = tile.stages is not None and state_of(save.economy, tile.card).work is None
        assert lasts <= tile.tap_takes + 1 if joined else abs(lasts - tile.tap_takes) <= 1, "others may join a stage as it starts"


def test_a_stage_not_begun_never_takes_longer_than_its_tile_says(tiles: list[tuple[Save, CardView]], made: Catalogue) -> None:
    """The tile counts the player's hands alone (888): others who join as it starts only make it end sooner."""
    seen_any = False
    for save, tile in tiles:
        if tile.stages is None or state_of(save.economy, tile.card).work is not None:
            continue
        seen_any = True
        ends = seen(did(save, made, Send(tile.card, ())), made, tile.card).ready_at
        assert ends is not None and tile.tap_takes is not None and ends - save.economy.time <= tile.tap_takes + 1, tile.card
    assert seen_any


def test_with_others_on_the_job_its_time_and_its_end_count_them(town: Save, made: Catalogue) -> None:
    track, theirs = CardId("larder_floor"), MixId("theirs")
    alone = seen(town, made, track).tap_takes
    save = did(did(town, made, SaveMix(theirs, (CardShare(track, 10_000),), "t")), made, RunMix(PersonId("lucy"), theirs))
    said = seen(save, made, track)
    assert alone is not None and said.tap_takes is not None and said.tap_takes < alone and said.ready_at is not None
    begun = did(save, made, Send(track, ()))
    ends = seen(begun, made, track).ready_at
    assert ends is not None and abs(ends - save.economy.time - said.tap_takes) <= 1 and ends < said.ready_at
    assert state_of(advance(begun, made, ends).save.economy, track).stage == 1
