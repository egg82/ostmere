"""863: the first four rounds by hand of an everyday job are short, and each brings a whole one of what the job makes."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.economy.cardlife.run_in import BY_HAND, lasts
from ashfall_app.economy.hands.claims import on_owed
from ashfall_app.economy.hands.line_runs import quickened
from ashfall_app.economy.settling.balance import table
from ashfall_app.economy.shares import Part, Use, Worker
from ashfall_app.economy.skills.tops import lift_of, steps
from ashfall_app.economy.stages import runs_by_tap
from ashfall_app.economy.state import Learned
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.api import view
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import HOUR
from tests.game.taps.test_tap_a_round import JOBS, LATE, LINES, first, later, made, shown, tap, town, whole
from tests.game.joined import done_work

__all__ = ["made", "town", "whole"]
SHORT = (20, 45, 90, 180)
LONG = ("walk_snares", *JOBS, *LATE)
"""Each takes an hour of hands or more for one round (867)."""
EACH = tuple(card for card in LINES if card not in LONG)


@pytest.fixture(scope="module")
def fresh(town: Save) -> Save:
    """No round by hand is done yet."""
    left = {name: n for name, n in town.economy.tallies.items() if not name.startswith("by_hand:")}
    return replace(town, economy=replace(town.economy, tallies=left))


def stocked(save: Save, made: Catalogue, card: str) -> Save:
    """Enough of what one round takes, and none of what it makes."""
    kind, now = made.cards[CardId(card)], save.economy.time
    line = kind.standing
    takes = [s for s, _ in line.takes] if line else [s for case in kind.inputs for s in case.value]
    stores = {s: put(30 * ONE, now) for s in takes} | ({line.makes[0][0]: put(6 * ONE, now)} if line else {})
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, **stores}))


def alone(save: Save) -> Save:
    """Nobody's mix is on, the player's least of all."""
    days = save.economy.days
    return replace(save, economy=replace(save.economy, days={**days, PLAYER: replace(days[PLAYER], active=None)}))


def rounds(save: Save, made: Catalogue, card: str, taps: int) -> list[tuple[int, int, int]]:
    """Of each tap: how long its bar says it is, when that ends, and what it brings that nobody else would have."""
    out = list[tuple[int, int, int]]()
    for _ in range(taps):
        save = stocked(save, made, card)
        run = tap(save, made, card)
        tile = shown(run, made, card)
        assert tile.ready_at is not None and done_work(tile) in (0, None)
        span = tile.ready_at - save.economy.time
        nearly = later(run, made, span - 1)
        end = later(nearly, made, 1)
        assert end.economy.days[PLAYER].tap is None and (card not in LINES or nearly.economy.days[PLAYER].tap == card)
        out.append((tile.work, span, first(end, made, card) - first(later(save, made, span), made, card) if made.cards[CardId(card)].standing else 0))
        save = end
    return out


@pytest.mark.parametrize("done", [0, 3], ids=["first", "last"])
@pytest.mark.parametrize("card", EACH)
def test_the_first_four_are_short_and_each_brings_a_whole_one(fresh: Save, made: Catalogue, card: str, done: int) -> None:
    """Taps one to three, and then four and five."""
    save = replace(fresh, economy=replace(fresh.economy, tallies={**fresh.economy.tallies, **({f"by_hand:{card}": done} if done else {})}))
    got = rounds(alone(save), made, card, 2 if done else 3)
    assert [(said, span) for said, span, _ in got[:len(SHORT) - done]] == [(n, n) for n in SHORT[done:][:3]]
    assert not done or got[1][0] == got[1][1] >= 300
    assert card not in LINES or all(abs(more - ONE) <= ONE // 100 for _, _, more in got)


def test_the_tile_the_bar_and_the_queue_say_the_seconds_it_takes(fresh: Save, made: Catalogue) -> None:
    before = shown(fresh, made, "dig_roots")
    run = later(tap(alone(fresh), made, "dig_roots"), made, 5)
    seen = view(run, made)
    tile = next(c for c in seen.cards if c.card == "dig_roots")
    assert (before.work, tile.work, done_work(tile), seen.queue.rows[0].work, seen.queue.rows[0].done) == (20, 20, 5, 20, 5)
    assert tile.ready_at == run.economy.time + 15 and tile.fill
    assert abs(tile.fill.start_value * 4 - ONE) < ONE // 100 and abs(tile.fill.rate * 20 - ONE) < ONE // 100


@pytest.mark.parametrize("card", LONG)
def test_a_round_of_an_hour_or_more_lasts_all_of_it_from_the_first_tap_on(fresh: Save, made: Catalogue, card: str) -> None:
    save = alone(stocked(fresh, made, card))
    run = tap(save, made, card)
    ready, work = shown(run, made, card).ready_at, shown(run, made, card).work
    assert work >= HOUR and ready is not None and ready - save.economy.time == work
    end = later(run, made, work)
    assert end.economy.days[PLAYER].tap is None and f"by_hand:{card}" not in end.economy.tallies


def test_every_everyday_job_of_the_sheets_has_the_short_rounds_but_those_of_an_hour_or_more(whole: Catalogue) -> None:
    """A line makes its first thing by the hand-hour, and one that makes no more than one of them takes an hour for it."""
    jobs = [c for c in whole.cards.values() if runs_by_tap(c)]
    long = {c.id for c in jobs if (c.standing.makes[0][1] <= 1 if c.standing else min(case.value for case in c.work_hh) >= 1)}
    assert {*LONG} <= long and {c.id for c in jobs if lasts({}, c) is None} == long
    assert {lasts({BY_HAND + c.id: n}, c) for c in jobs if c.id not in long for n in range(4)} == {*SHORT}


def test_a_mix_counts_nothing(fresh: Save, made: Catalogue) -> None:
    assert not [name for name in later(fresh, made, HOUR).economy.tallies if name.startswith("by_hand:")]


@pytest.mark.parametrize("saved", [False, True], ids=["away", "saved"])
def test_a_save_and_time_away_in_mid_round_change_nothing(fresh: Save, made: Catalogue, saved: bool) -> None:
    run = later(tap(fresh, made, "cook_pot"), made, 7)
    one = later(run, made, 60)
    assert one.economy == (later(decode(encode(run)), made, 60) if saved else later(run, made, 60, 30)).economy
    assert one.economy.tallies["by_hand:cook_pot"] == 1


def test_a_round_that_is_left_keeps_what_is_done(fresh: Save, made: Catalogue) -> None:
    """The store of what it takes runs dry, and is filled a minute later."""
    run = later(tap(alone(fresh), made, "cook_pot"), made, 8)
    roots, now = StoreId("roots"), run.economy.time
    off = replace(run, economy=replace(run.economy, days={**run.economy.days, PLAYER: replace(run.economy.days[PLAYER], tap=None)},
                                       stores={**run.economy.stores, roots: put(0, now)}))
    off = later(off, made, 60)
    assert shown(off, made, "cook_pot").work == 20 and "by_hand:cook_pot" not in off.economy.tallies
    on = tap(stocked(off, made, "cook_pot"), made, "cook_pot")
    tile = shown(on, made, "cook_pot")
    assert (tile.work, done_work(tile), tile.ready_at) == (20, 8, on.economy.time + 12)


@pytest.mark.parametrize("gains", [False, True], ids=["level", "a level gained"])
def test_a_short_round_teaches_what_its_piece_teaches(town: Save, fresh: Save, made: Catalogue, gains: bool) -> None:
    """One whole one of roots is ten minutes of hands, whether they take that long or twenty seconds, and a level gained in it moves neither
    its end nor its piece."""
    skill = made.cards[CardId("dig_roots")].skill[0].value
    assert skill is not None
    lifts = [e for e in made.effects.values() if lift_of(e) == skill and not e.same_pace and sum(steps(e)) > HOUR][:2]
    done = steps(lifts[0])[0] - 300 if gains else 0

    def after(save: Save, seconds: int) -> tuple[int, int]:
        save = stocked(alone(save), made, "dig_roots")
        learned = Learned(Segment(save.economy.time, done, 0), tuple(e.id for e in lifts))
        save = replace(save, economy=replace(save.economy, skills={**save.economy.skills, skill: learned}))
        end = later(tap(save, made, "dig_roots"), made, seconds)
        assert end.economy.days[PLAYER].tap is None
        return end.economy.skills[skill].work.start_value - done, first(end, made, "dig_roots") - first(later(save, made, seconds), made, "dig_roots")
    (short, piece), (whole_one, _) = after(fresh, 20), after(town, 600)
    assert abs(short - whole_one) <= 1 and whole_one >= 540 and abs(piece - ONE) <= ONE // 100


def test_hours_owed_and_a_claim_on_another_card_go_no_faster() -> None:
    """A quarter of the day is a claim's, on another card, and a quarter goes to hours owed."""
    tapped, other = CardId("a"), CardId("b")
    parts = (Part(EffectId("on_b"), Fraction(1, 4), other), Part(EffectId("owed"), Fraction(1, 4), None, 0))
    player = Worker(((PLAYER, Fraction(1)),), ({other: Fraction(1, 4), tapped: Fraction(1, 2)},), parts)
    helper = replace(player, people=((PersonId("x"), Fraction(1)),))
    both = replace(player, people=(*player.people, *helper.people))
    now = quickened((both,), tapped, Fraction(30))
    hands = table((Use(tapped, worked=True), Use(other, worked=True)), now, {})
    assert hands.each[PLAYER] == {tapped: 15, other: Fraction(1, 4)} and hands.each[PersonId("x")] == {tapped: Fraction(1, 2), other: Fraction(1, 4)}
    assert on_owed(now) == on_owed((both,)) == {0: Fraction(1, 2)}


def test_a_day_in_a_short_round_still_comes_to_one(fresh: Save, made: Catalogue) -> None:
    bar = view(tap(fresh, made, "dig_roots"), made).day
    assert bar.idle == 0 and not bar.claims


def test_a_town_is_not_reused_for_a_round_of_another_length(fresh: Save, made: Catalogue) -> None:
    """The second and the third round differ in nothing but the count."""
    run = tap(alone(fresh), made, "dig_roots")
    second, third = (replace(run, economy=replace(run.economy, tallies={**run.economy.tallies, BY_HAND + "dig_roots": n})) for n in (1, 2))
    assert [shown(save, made, "dig_roots").ready_at for save in (second, third, second)] == [45, 90, 45]
