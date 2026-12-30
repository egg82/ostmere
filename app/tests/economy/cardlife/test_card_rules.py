"""What EN37, EN38, EN39, EN65 and EN105 say beside the one scenario each names (tests/economy/test_cards.py has those)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Any

from ashfall_app.design.cards import ByCrew, ByParty, Card, EachSeason, Setting, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Cases, Fact, Name, Op, Value
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PLAYER, PersonId, StateId
from ashfall_app.economy.cards import Wait, all_day, send, state_of, waits
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Economy, Finished
from ashfall_app.economy.steps import Chosen, Dawn, Sent, apply, dawn
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.small import DAY, HOUR, OPEN, begun, card, line, small, there
from tests.economy.towns import facts_of, holding

JOB, WAY = CardId("job"), StateId("way")
READY = Atom(Fact.STATE, "ready")
A, B = PersonId("a"), PersonId("b")
PARTY = ByParty((Case(ALWAYS, 2),), 1, (A, B), (), ALWAYS, ())
MINE = ByCrew(PersonTarget(PLAYER))


def job(inputs: Mapping[str, int] | None = None, work: int = 0, name: str = "job", **more: Any) -> Card:
    return replace(card(name, inputs), **{"work_hh": (Case(ALWAYS, Fraction(work)),), **more})


def told(ready: bool = False, way: str = "low", season: str = "still") -> dict[Name, Value]:
    return {**OPEN, (Fact.STATE, "ready"): ready, (Fact.STATE, "way"): way, (Fact.STATE, "season"): season}


def ends(loop: Loop, hours: int) -> Finished:
    done = loop.run(loop.economy.time + hours * HOUR)
    assert done is not None
    return done


def at_dawn(economy: Economy, made: Catalogue, facts: Mapping[Name, Value], *due: Dawn) -> Economy:
    return dawn(economy, made, facts_of(made, facts), frozenset(due), 1).economy


def test_a_first_stage_waits_too_and_one_under_way_isnt_stopped() -> None:
    made = small(cards=(only := job(work=6, stages=2, needs={1: READY, 2: Atom(Fact.STATE, "later")}),))
    loop = begun(send(holding(), JOB, ()), made, told(), {"job": 1})
    assert loop.run(DAY) is None and waits(loop.now().town, only) == (Wait.NEEDS,)
    going = begun(loop.economy, made, told(True), {"job": 1})
    assert going.run(DAY + HOUR) is None
    after = begun(going.economy, made, told(), {"job": 1})
    assert ends(after, 6).at == DAY + 6 * HOUR, "only the start of a stage waits"
    assert after.run(5 * DAY) is None and waits(after.now().town, only) == (Wait.NEEDS,)


def test_every_trip_is_a_whole_one_and_the_next_can_be_somebody_else() -> None:
    made = small(cards=(job(stages=None, doer=PARTY, hours_out=(Case(ALWAYS, 12),), settings=(Setting(WAY, (Case(ALWAYS, ("low", "high")),)),)),))
    loop = begun(send(holding(), JOB, (A,)), made, told(), out=12)
    assert loop.run(HOUR) is None
    swapped = begun(send(loop.economy, JOB, (B,)), made, told(way="high"), out=12)
    first, second = ends(swapped, 13), ends(swapped, 13)
    assert first.trip and first.trip.people == (A,) and first.settings == {WAY: "low"}
    assert second.trip and second.trip.people == (B,) and second.settings == {WAY: "high"}
    assert first.last and second.last, "the story applies the card's marks at each"


OFFERS: Cases[tuple[Value, ...]] = (Case(READY, ("low", "high", "top")), Case(ALWAYS, ("low", "high")))


def test_a_setting_moved_during_a_stage_counts_from_the_next() -> None:
    made = small(cards=(job(work=6, stages=2, settings=(Setting(WAY, OFFERS),)),))
    loop = begun(send(holding(), JOB, ()), made, told(), {"job": 1})
    assert loop.run(HOUR) is None
    moved = apply(loop.economy, made, facts_of(made, told(way="high")), (Chosen(JOB, WAY),)).economy
    later = begun(moved, made, told(way="high"), {"job": 1})
    assert ends(later, 6).settings == {WAY: "low"} and ends(later, 7).settings == {WAY: "high"}


def test_a_value_taken_away_again_falls_again() -> None:
    made = small(cards=(job(work=6, stages=9, settings=(Setting(WAY, OFFERS),)),))
    economy = holding()
    for _ in range(2):
        chosen = apply(economy, made, facts_of(made, told(True, "top")), (Chosen(JOB, WAY),)).economy
        assert not state_of(chosen, JOB).fell
        loop = begun(chosen, made, told(False, "top"))
        assert loop.run(chosen.time + HOUR) is None and loop.sets == ({WAY: SetTo("low")},)
        economy = loop.economy
        assert state_of(economy, JOB).fell == {WAY}


def test_a_value_gone_while_the_card_was_off_the_screen_falls_as_it_comes_back() -> None:
    shown = Atom(Fact.STATE, "season", Op.IS, "drift")
    made = small(cards=(job(work=6, when=shown, settings=(Setting(WAY, OFFERS),)),))
    loop = begun(holding(), made, told(way="top"))
    assert loop.run(HOUR) is None and not loop.sets
    back = begun(loop.economy, made, told(way="top", season="drift"), {"job": 1})
    assert back.run(2 * HOUR) is None and back.sets == ({WAY: SetTo("low")},)


def test_a_line_in_the_mix_has_its_setting_fall_too() -> None:
    made = small(cards=(replace(line("job", {"cord": 1}), settings=(Setting(WAY, OFFERS),)),))
    loop = begun(holding(), made, told(way="top"), {"job": 1})
    assert loop.run(HOUR) is None and loop.sets == ({WAY: SetTo("low")},)


def test_a_card_that_comes_back_reads_its_price_again() -> None:
    price = (Case(READY, {StoreId("wood"): Fraction(7)}), Case(ALWAYS, {StoreId("wood"): Fraction(4)}))
    made = small(cards=(replace(job(work=6, again=EachSeason("drift")), inputs=price),))
    loop = begun(send(holding(wood=20), JOB, ()), made, told(), {"job": 1})
    assert ends(loop, 7).last and there(loop.economy, "wood") == 16
    rested = begun(loop.economy, made, told(), {"job": 1})
    assert rested.run(DAY) is None
    back = begun(send(at_dawn(rested.economy, made, told(True, season="drift"), Dawn.TURN), JOB, ()), made, told(True, season="drift"), {"job": 1})
    assert ends(back, 7).last and there(back.economy, "wood") == 9


def test_what_comes_back_waits_to_be_sent_and_tapped_again() -> None:
    walk = job({"wood": 1}, again=EachSeason("drift"), doer=PARTY, hours_out=(Case(ALWAYS, 12),))
    for back, first in ((walk, (A,)), (job({"wood": 1}, again=EachSeason("drift"), doer=MINE), ())):
        made = small(cards=(back,))
        economy = apply(holding(wood=5), made, facts_of(made, told()), (Sent(JOB, first),)).economy
        loop = begun(economy, made, told(), {"job": 1}, out=12)
        assert ends(loop, 13).last and loop.run(DAY) is None
        turned = at_dawn(loop.economy, made, told(season="drift"), Dawn.TURN)
        idle = begun(turned, made, told(season="drift"), {"job": 1}, out=12)
        assert idle.run(3 * DAY) is None and state_of(idle.economy, JOB).stage == 0
        again = apply(idle.economy, made, facts_of(made, told(season="drift")), (Sent(JOB, first),)).economy
        assert ends(begun(again, made, told(season="drift"), {"job": 1}, out=12), 13).last


BURN = {"own_days": 1, "oil": 3}


def test_a_burn_goes_on_over_dawns_that_nobody_sees() -> None:
    made = small(cards=(job(BURN, stages=2, doer=MINE),))
    economy, done = apply(holding(oil=6), made, facts_of(made, OPEN), (Sent(JOB),)).economy, list[tuple[int, bool]]()
    for day in (1, 2, 3):
        loop = begun(economy, made)
        while (told_ := loop.run(day * DAY)) is not None:
            done.append((told_.at, told_.last))
        economy = at_dawn(loop.economy, made, OPEN)
    assert done == [(DAY, False), (2 * DAY, True)]


def test_a_burn_that_runs_short_goes_on_without_another_tap() -> None:
    made = small(cards=(only := job(BURN, stages=2, doer=MINE),))
    loop = begun(apply(holding(oil=4), made, facts_of(made, OPEN), (Sent(JOB),)).economy, made)
    assert not ends(loop, 25).last and loop.run(3 * DAY) is None
    assert waits(loop.now().town, only) == (Wait.PILE,) and all_day(loop.now().town) == (), "the player's day is their own again"
    filled = begun(replace(loop.economy, stores={**loop.economy.stores, **holding(3 * DAY, oil=5).stores}), made)
    assert ends(filled, 25).last and filled.economy.time == 4 * DAY


def test_two_burns_never_share_a_day() -> None:
    one, two = job(BURN, doer=MINE), job(BURN, name="other", doer=MINE)
    made = small(cards=(one, two))
    loop = begun(apply(holding(oil=6), made, facts_of(made, OPEN), (Sent(JOB), Sent(two.id))).economy, made)
    assert loop.run(HOUR) is None and all_day(loop.now().town) == (JOB,) and waits(loop.now().town, two) == (Wait.DAY,)
    first, second = ends(loop, 24), ends(loop, 25)
    assert [(d.card, d.at) for d in (first, second)] == [(JOB, DAY), (two.id, 2 * DAY)]
