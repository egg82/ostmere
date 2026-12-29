"""How a card starts, waits, repeats and ends: EN37, EN38, EN39, EN40, EN65 and EN105, each on one small save."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Any

from ashfall_app.design.cards import ByCrew, ByParty, Card, EachSeason, Mark, Setting, SetTo
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Not, Op, Value
from ashfall_app.design.effects import CardTarget, On, Per, PersonTarget, StoreTarget
from ashfall_app.design.ids import PLAYER, PersonId, StateId
from ashfall_app.economy.cards import Wait, all_day, chosen, send, state_of, waits
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import CardShare, Day, Economy, Finished, Mix
from ashfall_app.economy.steps import Chosen, Dawn, Sent, apply, dawn
from ashfall_app.economy.went import as_it_went
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import DAY, HOUR, OPEN, begun, card, line, rate, small, there
from tests.economy.towns import facts_of, holding

JOB = CardId("job")
ANSWERED = Atom(Fact.STATE, "answered")
PARTY = ByParty((Case(ALWAYS, 2),), 1, (PersonId("a"), PersonId("b")), (), ALWAYS, ())


def job(inputs: Mapping[str, int] | None = None, work: int = 0, **more: Any) -> Card:
    return replace(card("job", inputs), **{"work_hh": (Case(ALWAYS, Fraction(work)),), **more})


def ends(loop: Loop, hours: int) -> Finished:
    """The next finish, no later than so many hours on."""
    done = loop.run(loop.economy.time + hours * HOUR)
    assert done is not None
    return done


def why(loop: Loop, made: Card) -> tuple[Wait, ...]:
    return waits(loop.now().town, made)


def test_a_stage_waits_for_what_it_needs_and_the_card_says_so() -> None:
    made = job({"wood": 4}, 6, stages=2, needs={2: ANSWERED})
    loop = begun(send(holding(wood=3), made.id, ()), small(rate("wood", On.STORE, "wood", 1), cards=(made,)), hands={"job": 3})
    assert loop.run(1) is None and why(loop, made) == (Wait.PILE,)
    assert ends(loop, 24).stage == 1
    loop.run(loop.economy.time + 10 * DAY)
    assert state_of(loop.economy, JOB).stage == 1 and why(loop, made) == (Wait.NEEDS,)
    answered = begun(loop.economy, small(cards=(made,)), {**OPEN, (Fact.STATE, "answered"): True}, {"job": 3})
    done = ends(answered, 24)
    assert (done.stage, done.last) == (2, True) and why(answered, made) == ()


def test_three_trips_and_a_stop() -> None:
    made = job(stages=None, doer=PARTY, hours_out=(Case(ALWAYS, 12),), brings={StoreId("stones"): Fraction(5)})
    catalogue = small(cards=(made,))
    loop = begun(send(holding(), JOB, (PersonId("a"),)), catalogue, out=12)
    trips = [ends(loop, 13) for _ in range(3)]
    assert [t.at for t in trips] == [12 * HOUR, 24 * HOUR, 36 * HOUR]
    assert all(t.trip and t.trip.people == ("a",) and t.brought == {"stones": units(5)} for t in trips)
    assert loop.run(40 * HOUR) is None
    off = apply(loop.economy, catalogue, facts_of(catalogue, OPEN), (Sent(JOB),)).economy
    after = begun(off, catalogue, out=12)
    assert ends(after, 24).at == 48 * HOUR
    assert after.run(20 * DAY) is None and there(after.economy, "stones") == 20


def test_a_crews_card_without_end_goes_on_while_it_has_hands() -> None:
    catalogue = small(cards=(job(work=6, stages=None, brings={StoreId("stones"): Fraction(2)}),))
    loop = begun(holding(), catalogue, hands={"job": 2})
    assert [ends(loop, 4).at for _ in range(3)] == [3 * HOUR, 6 * HOUR, 9 * HOUR]
    assert begun(loop.economy, catalogue).run(9 * DAY) is None


def test_a_card_with_no_end_and_nothing_to_do_never_finishes() -> None:
    assert begun(holding(), small(cards=(job(stages=None),))).run(DAY) is None
    party = small(cards=(job(stages=None, doer=PARTY),))
    loop = begun(send(holding(), JOB, (PersonId("a"),)), party)
    assert loop.run(DAY) is None and state_of(loop.economy, JOB).trip is None and why(loop, party.cards[JOB]) == ()


WAY = StateId("way")


def way(value: str, more: bool) -> dict[Name, Value]:
    return {**OPEN, (Fact.STATE, "way"): value, (Fact.STATE, "answered"): more}


def test_a_setting_falls_when_its_value_goes_and_stays_there() -> None:
    made = job(work=6, stages=3, settings=(Setting(WAY, (Case(ANSWERED, ("low", "high")), Case(ALWAYS, ("low",)))),))
    catalogue = small(cards=(made,))
    loop = begun(send(holding(), JOB, ()), catalogue, way("high", True), {"job": 1})
    assert loop.run(HOUR) is None and not loop.sets
    gone = begun(loop.economy, catalogue, way("high", False), {"job": 1})
    assert gone.run(2 * HOUR) is None
    assert gone.sets == ({WAY: SetTo("low")},) and state_of(gone.economy, JOB).fell == {WAY}
    back = begun(gone.economy, catalogue, way("low", True), {"job": 1})
    done = ends(back, 6)
    assert not back.sets and state_of(back.economy, JOB).fell == {WAY}
    assert done.settings == {WAY: "high"}, "the stage was under way when the value went"
    assert not state_of(apply(back.economy, catalogue, back.live, (Chosen(JOB, WAY),)).economy, JOB).fell
    assert chosen(back.economy, JOB, WAY) != back.economy


def test_a_setting_off_the_screen_is_left_alone() -> None:
    made = job(work=6, when=ANSWERED, settings=(Setting(WAY, (Case(ALWAYS, ("low",)),)),))
    loop = begun(holding(), small(cards=(made,)), way("high", False))
    assert loop.run(HOUR) is None and not loop.sets


def test_marks_read_who_went_and_what_was_set_as_they_left() -> None:
    marks = (Mark(Atom(Fact.SENT, "job", Op.IS, "a"), {StateId("went"): SetTo("a")}),
             Mark(Atom(Fact.PARTY, "job", Op.AT_LEAST, 2), {StateId("many"): SetTo(True)}),
             Mark(Atom(Fact.STATE, "way", Op.IS, "high"), {StateId("up"): SetTo(True)}))
    made = job(doer=PARTY, hours_out=(Case(ALWAYS, 12),), marks=marks, settings=(Setting(WAY, (Case(ALWAYS, ("low", "high")),)),))
    catalogue = small(cards=(made,))

    def marked(*people: str) -> set[str]:
        sent = send(holding(), JOB, tuple(PersonId(p) for p in people))
        left = begun(sent, catalogue, way("high", True), out=12)
        assert left.run(HOUR) is None
        home = begun(left.economy, catalogue, way("low", True), out=12)
        done = ends(home, 12)
        facts = as_it_went(home.now().town, JOB, done.trip, done.settings)
        return {str(s) for m in marks if facts.holds(m.when) for s in m.sets}
    assert marked("a") == {"went", "up"}
    assert marked("b", "c") == {"many", "up"}


def test_a_card_a_season_brings_comes_back_the_second_time_too() -> None:
    made = job(work=6, again=EachSeason("drift"))
    catalogue = small(cards=(made,))

    def turned(economy: Economy, season: str) -> Economy:
        facts = facts_of(catalogue, {**OPEN, (Fact.STATE, "season"): season})
        return dawn(economy, catalogue, facts, frozenset({Dawn.TURN}), 1).economy

    economy = holding()
    for tries in range(3):
        loop = begun(send(economy, JOB, ()), catalogue, hands={"job": 1})
        assert ends(loop, 7).last and loop.run(loop.economy.time + DAY) is None
        other = turned(loop.economy, "still")
        assert state_of(other, JOB).stage == 1, "another season leaves it done"
        economy = turned(other, "drift")
        assert (state_of(economy, JOB).stage, state_of(economy, JOB).turns) == (0, tries + 1)


def test_one_tap_burns_for_two_days() -> None:
    made = job({"own_days": 1, "oil": 3}, stages=2, doer=ByCrew(PersonTarget(PLAYER)))
    catalogue = small(cards=(made,))
    loop = begun(holding(oil=6), catalogue)
    assert loop.run(DAY) is None and why(loop, made) == (Wait.TAP,)
    tapped = begun(apply(loop.economy, catalogue, loop.live, (Sent(JOB),)).economy, catalogue)
    first = ends(tapped, 48)
    assert (first.at, first.last) == (2 * DAY, False)
    assert tapped.run(2 * DAY + HOUR) is None and all_day(tapped.now().town) == (JOB,)
    second = ends(tapped, 48)
    assert (second.at, second.last) == (3 * DAY, True) and there(tapped.economy, "oil") == 0
    assert all_day(tapped.now().town) == ()


def test_a_rate_fires_once_as_it_first_holds() -> None:
    catalogue = small(rate("gift", On.STORE, "fat", 5, Per.ONCE, when=ANSWERED))
    loop = begun(holding(), catalogue)
    assert loop.run(HOUR) is None and StoreId("fat") not in loop.economy.stores
    economy = loop.economy
    for facts in (way("low", True), way("low", False), way("low", True)):
        later = begun(economy, catalogue, facts)
        assert later.run(economy.time + HOUR) is None
        economy = later.economy
    assert there(economy, "fat") == 5


def test_a_rate_fires_each_time_its_card_is_done_after_the_marks() -> None:
    per = replace(rate("eats", On.NEED, "meat", 2, Per.EACH, when=ANSWERED), each=(CardTarget(JOB),))
    catalogue = small(per, cards=(job(work=6, stages=None),))
    loop = begun(holding(meat=9), catalogue, hands={"job": 1})
    assert ends(loop, 7) and there(loop.economy, "meat") == 9
    marked = begun(loop.economy, catalogue, way("low", True), {"job": 1})
    assert marked.run(8 * HOUR) is None and there(marked.economy, "meat") == 7
    assert ends(marked, 7) and marked.run(13 * HOUR) is None and there(marked.economy, "meat") == 5


def test_a_rate_comes_with_each_thing_a_line_uses() -> None:
    per = replace(rate("fat", On.YIELD, "fat", "1/2", Per.USED), each=(StoreTarget(StoreId("meat")),), within=(CardTarget(CardId("pot")),))
    loop = begun(holding(meat=9), small(per, cards=(line("pot", {"soup": 1}, {"meat": 1}),)), hands={"pot": 1})
    assert loop.run(4 * HOUR) is None
    assert (there(loop.economy, "meat"), there(loop.economy, "fat")) == (5, 2)


def test_stages_end_the_same_wherever_a_span_is_cut() -> None:
    """The player's share begins each, as it takes something (857 b)."""
    made = job({"wood": 5}, 7, stages=None, brings={StoreId("stones"): Fraction(1)})
    catalogue = small(rate("wood", On.STORE, "wood", "5/3"), cards=(made,))

    def played(stops: list[int]) -> tuple[Economy, int]:
        share = Mix(MixId("on_it"), "on_it", (CardShare(JOB, 10_000),))
        economy, done = replace(holding(), mixes=(share,), days={PLAYER: Day(share.id)}), 0
        for stop in stops:
            loop = begun(economy, catalogue, hands={"job": Fraction(3, 7)})
            while loop.run(stop) is not None:
                done += 1
            economy = loop.economy
        return economy, done
    whole = played([3 * DAY])
    assert whole[1] >= 3 and played([1, 4001, 50_003, 58_800, 101_111, 3 * DAY]) == whole


def test_a_closed_card_says_nothing() -> None:
    made = job(when=Not(ALWAYS))
    loop = begun(holding(), small(cards=(made,)))
    assert loop.run(DAY) is None and why(loop, made) == ()
