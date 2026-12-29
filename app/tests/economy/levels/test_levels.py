"""States that an amount sets: on from one level, off past another, each to the second."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import Effect, On
from ashfall_app.design.ids import StateId
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.measures import check
from ashfall_app.economy.cards import send
from ashfall_app.economy.state import Economy, Learned
from ashfall_app.engine.core.ids import SkillId
from tests.economy.cardlife.test_card_rules import A, JOB, PARTY, job
from tests.economy.skills.test_skills import CARVE, lift, town
from tests.economy.small import HOUR, Number, Played, begun, counted, line, rate, small
from tests.economy.towns import holding

COLD = Level(Measures.STORE, "heat", True, Fraction(3), Fraction(5))
"""On at 3, and off once it is past 5."""
WARM = Level(Measures.STORE, "heat", False, Fraction(5), Fraction(3))
"""The other way about: on at 5, and off once it is under 3."""
FALLS, RISES = rate("falls", On.NEED, "heat", 1), rate("rises", On.STORE, "heat", 1)


RUNS = Level(Measures.RUNNING, "carve", False, Fraction(1), None)


def leveled(made: Catalogue, levels: Mapping[str, Level]) -> Catalogue:
    states = {StateId(s): StateDef(StateId(s), StateKind.FLAG, (), None, None, measured=True, level=level) for s, level in levels.items()}
    return replace(made, states={**made.states, **states})


def heated(level: Level, heat: int, *rates: Effect) -> Played:
    return begun(holding(heat=heat), leveled(small(*rates, stores=("heat",)), {"it": level}))


def turned(loop: Played, to: int = 9 * HOUR) -> int | None:
    """The second at which the state changes, which the story is to see."""
    assert loop.run(to, frozenset({StateId("it")})) is None
    if loop.stood:  # the story's stop as a card stands, which game/going.py goes on from
        assert loop.run(to, frozenset({StateId("it")})) is None
    return loop.economy.time if loop.turned else None


@pytest.mark.parametrize(("at_most", "heat", "says"), [(True, 2, True), (True, 3, True), (True, 4, False),
                                                       (False, 2, False), (False, 3, True), (False, 4, True)])
def test_the_level_itself_is_enough(at_most: bool, heat: int, says: bool) -> None:
    assert counted(heated(Level(Measures.STORE, "heat", at_most, Fraction(3), None), heat), "it") is says


def test_the_second_it_comes_to_a_level() -> None:
    """At one an hour a store is at the next whole number on the hour, and past it a second later."""
    least, most = (Level(Measures.STORE, "heat", at_most, Fraction(3), None) for at_most in (False, True))
    assert turned(heated(least, 2, RISES)) == HOUR
    assert turned(heated(least, 4, FALLS)) == HOUR + 1
    assert turned(heated(most, 4, FALLS)) == HOUR
    assert turned(heated(most, 2, RISES)) == HOUR + 1


def test_between_its_two_levels_it_stays_as_it_was() -> None:
    for level, first, back in ((COLD, FALLS, RISES), (WARM, RISES, FALLS)):
        for heat in (4, 5) if level is COLD else (4, 3):
            assert counted(heated(level, heat), "it") is False
        start = 6 if level is COLD else 2
        loop = heated(level, start, first)
        assert turned(loop) == 3 * HOUR and counted(loop, "it") is True
        again = begun(loop.economy, leveled(small(back, stores=("heat",)), {"it": level}))
        assert turned(again) == 5 * HOUR + 1 and counted(again, "it") is False
        assert "it" in loop.economy.tallies and "it" not in again.economy.tallies


def test_a_state_with_one_level_leaves_nothing_in_the_save() -> None:
    loop = heated(replace(COLD, ends=None), 1)
    assert counted(loop, "it") is True and not loop.economy.tallies


def stove() -> Played:
    """Cold itself lights what warms the place, so it goes round and round between the two levels."""
    return heated(COLD, 6, FALLS, rate("stove", On.STORE, "heat", "17/7", when=Atom(Fact.STATE, "it")))


def thermostat(stops: tuple[int, ...]) -> tuple[Economy, list[int]]:
    loop, turns = stove(), list[int]()
    for stop in stops:
        while loop.economy.time < stop:
            assert loop.run(stop, frozenset({StateId("it")})) is None
            turns += [loop.economy.time] if loop.turned else []
            assert len(turns) < 40, "it turns on and off each second"
    return loop.economy, turns


def test_a_span_cut_anywhere_ends_the_same() -> None:
    whole, turns = thermostat((40 * HOUR,))
    assert len(turns) > 8
    cut, same = thermostat((turns[0] - 1, turns[0], turns[1] - 1, turns[1], turns[1] + 1, turns[2] + 777, 31 * HOUR + 5, 40 * HOUR))
    assert cut == whole and set(same) <= set(turns)
    unheard = stove()
    assert unheard.run(40 * HOUR) is None and unheard.economy == whole


def test_a_skill_comes_to_its_level_with_the_work() -> None:
    made = leveled(small(lift("first"), cards=(CARVE,)), {"it": Level(Measures.SKILL, "craft", False, Fraction(3), None)})
    loop = town(made, {"carve": 1})
    assert counted(loop, "it") is False
    assert turned(loop, 12 * HOUR) == 10 * HOUR and counted(loop, "it") is True


PRACTISED = Level(Measures.PRACTICE, "craft", False, Fraction(4, HOUR), None)


@pytest.mark.parametrize(("hands", "comes"), [(1, 4), (Fraction(1, 2), 8), (Fraction(3, 4), 6)])
def test_an_amount_of_practice_is_reached_with_the_work_and_not_as_it_starts(hands: Fraction | int, comes: int) -> None:
    loop = town(leveled(small(lift("first"), cards=(CARVE,)), {"it": PRACTISED}), {"carve": hands})
    assert counted(loop, "it") is False
    assert turned(loop, HOUR) == comes and counted(loop, "it") is True


def test_practice_is_waited_for_beside_a_head_start() -> None:
    made = leveled(small(lift("first"), cards=(CARVE,)), {"it": PRACTISED})
    taught = {SkillId("craft"): Learned(ahead=HOUR)}
    assert turned(town(made, {"carve": 1}, economy=replace(holding(), skills=taught)), HOUR) == 2


def test_no_part_of_a_second_of_practice_is_lost_as_the_hands_change() -> None:
    made = leveled(small(lift("first"), cards=(CARVE,)), {"it": PRACTISED})
    economy = town(made, {"carve": 1}).economy
    for to, hands in ((1, Fraction(1, 2)), (3, Fraction(1, 4)), (4, Fraction(1, 2))):
        loop = town(made, {"carve": hands}, economy=economy)
        assert loop.run(to) is None
        economy = loop.economy
    assert economy.skills[SkillId("craft")].work.start_value == 1
    assert turned(town(made, {"carve": Fraction(1, 2)}, economy=economy), HOUR) == 9


def test_a_level_is_still_waited_for_once_the_practice_before_it_is_done() -> None:
    made = leveled(small(lift("first"), cards=(CARVE,)), {"first": PRACTISED, "it": Level(Measures.SKILL, "craft", False, Fraction(2), None)})
    assert turned(town(made, {"carve": 1}), 12 * HOUR) == 4 * HOUR


def test_no_part_of_a_second_is_kept_past_the_top() -> None:
    loop = town(small(lift("first"), cards=(CARVE,)), {"carve": Fraction(1, 3)})
    assert loop.run(60 * HOUR + 1) is None
    learned = loop.economy.skills[SkillId("craft")]
    assert (learned.work.start_value, learned.part) == (19 * HOUR, 0)


@pytest.mark.parametrize(("hands", "says"), [({"carve": 1}, True), ({"carve": 0}, False), ({"other": 1}, False)])
def test_a_card_runs_while_hands_are_on_it(hands: Mapping[str, Number], says: bool) -> None:
    made = leveled(small(cards=(line("carve", {"spoons": 1}), line("other", {"cups": 1}))), {"it": RUNS})
    assert counted(begun(holding(), made, hands=hands), "it") is says


def test_a_card_runs_while_somebody_is_out_on_it() -> None:
    made = leveled(small(cards=(job(doer=PARTY, hours_out=(Case(ALWAYS, 12),)),)), {"it": replace(RUNS, of="job")})
    loop = begun(send(holding(), JOB, (A,)), made, out=12)
    assert counted(loop, "it") is False
    assert loop.run(HOUR, frozenset({StateId("it")})) is None and loop.afresh, "the story looks as a party leaves"
    assert loop.economy.time == 0 and counted(loop, "it") is True
    assert loop.run(13 * HOUR) is not None and loop.economy.time == 12 * HOUR and counted(loop, "it") is False


def test_a_card_runs_while_its_stage_passes_by_itself() -> None:
    made = leveled(small(cards=(job(passes=True, work=2),)), {"it": replace(RUNS, of="job")})
    loop = begun(holding(), made)
    assert turned(loop) == 0 and counted(loop, "it") is True
    done = begun(loop.economy, made)
    assert done.run(3 * HOUR) is not None and done.economy.time == 2 * HOUR and counted(done, "it") is False


def test_a_need_is_read_as_a_store_is() -> None:
    need = Level(Measures.NEED, "heat", True, Fraction(3), Fraction(5))
    assert turned(heated(need, 4, FALLS)) == HOUR
    assert turned(heated(need, 3, RISES)) == 2 * HOUR + 1


def test_a_state_with_a_level_is_counted_and_by_that_alone() -> None:
    check(leveled(small(), {"it": COLD}))
    with pytest.raises(ValueError, match="ash_some"):
        check(leveled(small(), {"ash_some": COLD}))
