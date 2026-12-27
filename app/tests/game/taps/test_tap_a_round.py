"""854: after the opening a tap on an everyday job does it, as in the opening: one round with all the player's hands, and the mix goes on."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.stages import runs_by_tap
from ashfall_app.economy.state import CardShare, CardState, Trip
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import RunMix, SaveMix, Send, SetQueue, Why
from ashfall_app.game.api import Done, act, advance, new_save, view
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.views.choices import CardView
from ashfall_app.economy.state import QueuedRun
from ashfall_app.engine.core.ids import MixId
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made as whole
from tests.game.joined import done_work

__all__ = ["whole"]

LINES = ("cut_wood", "scavenge", "dig_clay", "cut_poles", "stream_bed", "dig_roots", "cook_pot", "twist_cord", "smoke_meat", "walk_snares")
JOBS = ("hand_on_stone", "shovel_roofs")
LATE = ("warm_beds", "greens_hand")
MIX = MixId("m")
FLOOR = 300


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    """The real catalogue, with every job of i-1 to i-3 open."""
    return replace(whole, cards={**whole.cards, **{CardId(c): replace(whole.cards[CardId(c)], when=ALWAYS, needs={}) for c in (*LINES, *JOBS, *LATE)}})


@pytest.fixture(scope="module")
def town(made: Catalogue) -> Save:
    """Just past the opening and the short first rounds (863), with a mix of three jobs on, room for whatever is made and something of all that is taken."""
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    work = [made.cards[CardId(c)].standing for c in LINES]
    stores = {**save.economy.stores, **{s: put(0, save.economy.time) for w in work if w for s, _ in w.makes}}
    stores |= {s: put(6 * ONE, save.economy.time) for w in work if w for s, _ in w.takes} | {StoreId("damp_wood"): put(30 * ONE, save.economy.time)}
    done = {f"by_hand:{card}": 4 for card in (*LINES, *JOBS, *LATE)}
    save = replace(save, economy=replace(save.economy, stores=stores, tallies={**save.economy.tallies, **done}))
    parts = tuple(CardShare(CardId(c), 3333) for c in ("cut_wood", "scavenge", "dig_roots"))
    return did(did(save, made, SaveMix(MIX, parts, "m")), made, RunMix(PLAYER, MIX))


def did(save: Save, made: Catalogue, action: SaveMix | RunMix | SetQueue | Send) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def tap(save: Save, made: Catalogue, card: str) -> Save:
    ident = CardId(card)
    return did(save, made, SetQueue((QueuedRun(ident),), True) if made.cards[ident].standing else Send(ident, ()))


def shown(save: Save, made: Catalogue, card: str) -> CardView:
    return next(c for c in view(save, made).cards if c.card == card)


def later(save: Save, made: Catalogue, seconds: int, steps: int = 1) -> Save:
    start = save.economy.time
    for n in range(1, steps + 1):
        save = advance(save, made, start + seconds * n // steps).save
    return save


def first(save: Save, made: Catalogue, card: str) -> int:
    work = made.cards[CardId(card)].standing
    assert work
    return amount_in(save.economy, work.makes[0][0])


@pytest.mark.parametrize("card", (*LINES, *JOBS, *LATE))
def test_one_tap_is_one_round_and_the_mix_goes_on(town: Save, made: Catalogue, card: str) -> None:
    before = shown(town, made, card)
    assert before.lacks is None and not before.share_ask
    run = tap(town, made, card)
    tile = shown(run, made, card)
    assert view(run, made).days[0].job == card and tile.ready_at is not None and tile.fill is not None
    lasts = tile.ready_at - run.economy.time
    assert lasts >= FLOOR
    nearly = later(run, made, lasts - 1)
    end = later(nearly, made, 1)
    if card in LINES:   # others may help with a job, which then ends sooner
        assert view(nearly, made).days[0].job == card
    day = view(end, made).days[0]
    assert day.job is None and day.running == MIX and not end.economy.orders.queue
    if card in LINES:   # a whole one more than if nobody had tapped, with no mix on
        idle = replace(town, economy=replace(town.economy, days={**town.economy.days, PLAYER: replace(town.economy.days[PLAYER], active=None)}))
        more = first(later(tap(idle, made, card), made, lasts), made, card) - first(later(idle, made, lasts), made, card)
        assert more >= ONE and more % ONE <= ONE // 100


def test_a_tap_and_the_mix_give_the_same_hours(town: Save, made: Catalogue) -> None:
    """Half an hour: taps of the three jobs by turns, as long on each as the mix is."""
    def put_in(save: Save) -> list[int]:
        out = list[int]()
        for card in ("cut_wood", "scavenge", "dig_roots"):
            t, of = save.economy.tallies, f"worked:{card}"
            out.append(t.get(of, 0) + t.get(of + ":times", 0) * t.get(of + ":of", 0))
        return out
    mixed, by_hand = later(town, made, HOUR // 2), town
    for card, times in (("cut_wood", 2), ("scavenge", 2), ("dig_roots", 1)):
        for _ in range(times):
            by_hand = tap(by_hand, made, card)
            ends = shown(by_hand, made, card).ready_at
            assert ends is not None
            by_hand = advance(by_hand, made, ends).save
    assert abs(by_hand.economy.time - mixed.economy.time) <= 20
    assert all(abs(a - b) <= HOUR * 10 for a, b in zip(put_in(mixed), put_in(by_hand), strict=True)), (put_in(mixed), put_in(by_hand))


def test_thirty_steps_are_one(town: Save, made: Catalogue) -> None:
    run = later(tap(town, made, "dig_roots"), made, 100)
    assert later(run, made, 3000, 30).economy == later(run, made, 3000).economy


def test_a_second_tap_waits_in_next_for_the_hands(town: Save, made: Catalogue) -> None:
    run = later(tap(town, made, "dig_roots"), made, 60)
    got = act(run, made, run.economy.time, SetQueue((QueuedRun(CardId("cut_wood")), QueuedRun(CardId("dig_roots"))), True), run.actions)
    assert isinstance(got, Done), got
    assert got.save.economy.days[PLAYER].tap == "dig_roots"
    assert [(e.card, e.times) for e in got.save.economy.orders.queue if isinstance(e, QueuedRun)] == [("dig_roots", 1), ("cut_wood", 1)]
    assert (why := shown(run, made, "cut_wood").lacks) and why.why is Why.BUSY


def test_a_run_under_way_keeps_its_length_when_a_round_of_its_line_changes(town: Save, made: Catalogue) -> None:
    """The line now makes half as much an hour, so a whole one takes twice as long. This run ends when it was to; the next is longer."""
    run = later(tap(town, made, "dig_roots"), made, 60)
    card = made.cards[CardId("dig_roots")]
    assert card.standing
    makes = tuple((store, n / 2) for store, n in card.standing.makes)
    half = replace(made, cards={**made.cards, card.id: replace(card, standing=replace(card.standing, makes=makes))})
    before, after = shown(run, made, "dig_roots"), shown(decode(encode(run)), half, "dig_roots")
    assert (after.work, done_work(after), after.ready_at) == (before.work, done_work(before), before.ready_at)
    assert before.ready_at is not None and view(run, half).queue.rows[0].work == before.work
    end = later(run, half, before.ready_at - run.economy.time)
    assert view(end, half).days[0].job is None and not end.economy.orders.queue
    assert shown(end, half, "dig_roots").work == 2 * before.work


def test_a_line_goes_in_next_too_and_while_it_has_the_hands_the_others_can(town: Save, made: Catalogue) -> None:
    listed, run = did(town, made, SetQueue((QueuedRun(CardId("cut_wood")),))), tap(town, made, "cut_wood")
    assert view(listed, made).days[0].job == "cut_wood" and replace(listed.economy, orders=run.economy.orders) == run.economy
    assert [(e.card, e.times, e.taps) for s in (listed, run) for e in s.economy.orders.queue if isinstance(e, QueuedRun)] == [("cut_wood", 1, 0), ("cut_wood", 1, 1)]
    may = {c.card for c in view(run, made).cards if c.may_queue}
    assert {"scavenge", "dig_roots"} <= may and "cut_wood" not in may


def test_a_tap_while_the_player_is_out_is_refused_and_the_tile_says_so(town: Save, made: Catalogue) -> None:
    trip = next(c.id for c in made.cards.values() if c.hours_out and c.stretch != OPENING)
    out = replace(town.economy, cards={**town.economy.cards, trip: CardState(trip=Trip((PLAYER,), (), town.economy.time, town.economy.time + HOUR, {}))})
    away = replace(town, economy=out)
    for card, action in (("cut_wood", SetQueue((QueuedRun(CardId("cut_wood")),), True)), ("shovel_roofs", Send(CardId("shovel_roofs"), ()))):
        got = act(away, made, away.economy.time, action, away.actions)
        assert not isinstance(got, Done) and got.why is Why.BUSY and got.people == ((PLAYER, trip),)
        assert shown(away, made, card).cannot_go[0].people == ((PLAYER, trip),)
        said = next(c for c in wire_view(view(away, made)).cards if c.card == card)
        assert said.blocked and said.blocked.reason is None and said.cannot_go, "one line, the one that names the trip"


def test_dry_and_full_start_nothing(town: Save, made: Catalogue) -> None:
    def refusal(store: str, n: int, card: str) -> Why:
        save = replace(town, economy=replace(town.economy, stores={**town.economy.stores, StoreId(store): put(n, town.economy.time)}))
        got = act(save, made, save.economy.time, SetQueue((QueuedRun(CardId(card)),), True), save.actions)
        assert not isinstance(got, Done) and shown(save, made, card).lacks == got
        return got.why
    assert refusal("roots", 0, "cook_pot") is Why.SHORT
    assert refusal("stones", 10**6 * ONE, "scavenge") is Why.GREYED


def test_the_mix_and_the_tap_have_one_length(town: Save, made: Catalogue) -> None:
    mixed = later(town, made, 500)
    tile, run = shown(mixed, made, "cut_wood"), shown(tap(town, made, "cut_wood"), made, "cut_wood")
    done = done_work(tile)
    assert tile.fill and done is not None and tile.work == run.work
    assert abs(tile.fill.start_value * tile.work // ONE - done) <= 1
    assert shown(later(town, made, 3 * HOUR), made, "cut_wood").times


def test_a_mix_of_today_that_has_no_count_plays_on(town: Save, made: Catalogue) -> None:
    old = replace(town, economy=replace(town.economy, tallies={k: v for k, v in town.economy.tallies.items() if not k.startswith("worked:")}))
    assert "worked:cut_wood" in later(decode(encode(old)), made, 200).economy.tallies


def test_a_run_written_before_a_round_had_a_length_loads(town: Save, made: Catalogue) -> None:
    run = replace(town, economy=replace(town.economy, orders=replace(town.economy.orders, queue=(QueuedRun(CardId("forage"), 5),))))
    written = encode(run)
    assert written.count(',"of":0') == 1 and decode(written.replace(',"of":0', "")) == run


def test_a_job_that_takes_something_waits_for_a_tap_or_a_share(town: Save, made: Catalogue) -> None:
    """857 (b): nobody's job that takes its price as its round starts doesn't start it by itself."""
    card, wood = CardId("hand_on_stone"), StoreId("damp_wood")
    idle = later(town, made, 60)
    assert idle.economy.cards.get(card, CardState()).work is None and shown(idle, made, card).one_tap is not None
    none = replace(made, cards={**made.cards, card: replace(made.cards[card], inputs=())})
    assert amount_in(idle.economy, wood) == amount_in(later(town, none, 60).economy, wood)
    mix = did(idle, made, SaveMix(MIX, (CardShare(card, 3333),), "m"))
    assert later(mix, made, 60).economy.cards[card].work is not None
    assert later(tap(idle, made, card), made, 1).economy.cards[card].work is not None


def test_every_job_that_a_tap_runs_is_known_here(made: Catalogue) -> None:
    assert {c.id for c in made.cards.values() if runs_by_tap(c) and c.stretch in ("i-1", "i-2", "i-3")} == {*LINES, *JOBS}


