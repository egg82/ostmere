"""EN60 to EN62: tops, lessons and the head start, each on a small town that is moved once."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Name, Value
from ashfall_app.design.effects import Do, Effect, Meant, On, Per, PersonTarget, SkillTarget, StateTarget, Target, Top, Who
from ashfall_app.design.ids import PLAYER, EffectId, PersonId, StateId
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.skills.learning import A_LESSON, SkillNow, skills_now
from ashfall_app.economy.state import CardShare, Day, Economy, Learned, Mix
from ashfall_app.economy.steps import dawn
from ashfall_app.engine.core.ids import CardId, MixId, SkillId
from tests.economy.small import DAY, HOUR, OPEN, Played, card, line, rate, small, there, through, went
from tests.economy.towns import facts_of, holding

CRAFT = SkillId("craft")
LESSON = "a_lesson"


def seen(name: str) -> Condition:
    return Atom(Fact.SEEN, name)


def lift(name: str, when: Condition = ALWAYS, hours: int = 19, top: Top | None = None, within: tuple[Target, ...] = ()) -> Effect:
    """Three levels, at 4, 10 and 19 hand-hours of the usual 19."""
    return Effect(EffectId(name), On.TOP, "craft", Do.ADD, Fraction(3), Per.ONCE, None, (SkillTarget(CRAFT, top),), within, when,
                  sized_hh=Fraction(hours))


def skilled(of: Card) -> Card:
    return replace(of, skill=(Case(ALWAYS, CRAFT),))


CARVE = skilled(line("carve", {"spoons": 1}))


def lesson(who: Who, hours: int = 12) -> Card:
    return replace(skilled(card(LESSON)), doer=ByCrew(who), work_hh=(Case(ALWAYS, Fraction(hours)),), lesson=True)


def town(made: Catalogue, shares: Mapping[str, Fraction | int], facts: Mapping[Name, Value] = OPEN, who: str = PLAYER,
         economy: Economy | None = None) -> Played:
    working = (Worker(((PersonId(who), Fraction(1)),), ({CardId(c): Fraction(n) for c, n in shares.items()},)),)
    return Played(economy or holding(), made, facts, Asks(lambda _: working))


def now(loop: Played) -> SkillNow:
    at = loop.now()
    found, = skills_now(at.town, at.table.each)
    return found


def craft(loop: Played) -> Learned:
    return loop.economy.skills[CRAFT]


@pytest.mark.parametrize(("hours", "level"), [(3, 1), (4, 2), (9, 2), (10, 3), (18, 3), (19, 4), (40, 4)])
def test_a_skill_rises_to_its_top_and_no_further(hours: int, level: int) -> None:
    at = now(went(town(small(lift("a"), cards=(CARVE,)), {"carve": 1}), hours))
    assert (at.level, at.top, at.work, at.whole) == (level, 4, min(hours, 19) * HOUR, 19 * HOUR)
    assert (at.pace, at.next is None) == ((0, True) if level == 4 else (1, False))


def test_work_past_the_top_is_not_kept_for_the_next_part() -> None:
    made = small(lift("a"), lift("b", seen("later")), cards=(CARVE,))
    loop = went(town(made, {"carve": 1}), 100)
    later = went(town(made, {"carve": 1}, {**OPEN, (Fact.SEEN, "later"): True}, economy=loop.economy), 3)
    assert (now(later).level, now(later).top, now(later).work) == (4, 7, 22 * HOUR)


def test_nobody_elses_hours_raise_it() -> None:
    assert now(went(town(small(lift("a"), cards=(CARVE,)), {"carve": 1}, who="m1"), 40)).level == 1


def test_a_level_that_keeps_the_pace_makes_no_card_faster() -> None:
    """The first lift's three levels, at 4, 10 and 19 hours, leave the pace. Of the second's, 1 hour, 2.5 and 4.75 on, each quickens it."""
    lifts = (replace(lift("a"), same_pace=True), lift("b", hours=0))
    made = small(lifts[0], replace(lifts[1], sized_hh=Fraction(19, 4)), cards=(CARVE,), stores=("spoons",))
    loop, had = town(made, {"carve": 1}), 0
    hourly = list[Fraction]()
    for hour in range(1, 24):
        assert loop.run(hour * HOUR) is None
        spoons = there(loop.economy, "spoons")
        hourly.append(Fraction(spoons - had))
        had = spoons
    assert set(hourly[:19]) == {hourly[0]} and hourly[19] == hourly[0]
    assert hourly[20] == hourly[0] * Fraction(11, 10) and hourly[22] == hourly[0] * Fraction(121, 100)


def test_a_level_makes_its_card_a_tenth_faster() -> None:
    """Four hours at the first pace, six a tenth faster and ten a tenth faster again (the last nine to the top, one past it)."""
    loop = went(town(small(lift("a"), cards=(CARVE,), stores=("spoons",)), {"carve": 1}), 20)
    assert abs(there(loop.economy, "spoons") - (4 + 6 * Fraction(11, 10) + 9 * Fraction(121, 100) + Fraction(1331, 1000))) < Fraction(1, 1000)


def test_a_top_stays_up_and_a_second_top_is_lifted_once() -> None:
    made = small(lift("a", seen("x")), lift("b", seen("y"), top=Top.SECOND), lift("c", seen("z"), top=Top.SECOND), cards=(CARVE,))
    economy = holding()
    for name in ("x", "y", "z"):
        economy = went(town(made, {}, {**OPEN, (Fact.SEEN, name): True}, economy=economy), 1).economy
    assert craft(town(made, {}, economy=economy)).lifts == ("a", "b")


ASKED = StateId("o_scav")
MIX = Mix(MixId("m"), "M", (CardShare(CardId(LESSON), 10_000),))


@pytest.mark.parametrize(("answer", "theirs", "tops"), [("me", True, 7), ("nest", False, 4), ("left", False, 4)])
def test_a_lesson_goes_to_the_one_the_answer_names(answer: str, theirs: bool, tops: int) -> None:
    """Everybody would work, the player with the lesson in their mix, and it gets only its pupil's hands. The player learns by it only
    where it is their own."""
    made = small(lift("a"), lift("b", Atom(Fact.DONE, LESSON), within=(StateTarget(ASKED),)), cards=(replace(lesson(StateTarget(ASKED)), left=PersonId("nest")),))
    made = replace(made, people={PersonId(p): (Case(ALWAYS, True),) for p in ("nest", "piers")})
    facts: dict[Name, Value] = {**OPEN, (Fact.STATE, ASKED): answer}
    loop = Played(replace(holding(), mixes=(MIX,), days={PLAYER: Day(MIX.id)}), made, facts, Asks(hands_now))
    loop.run(1)
    on_it = {p for w in loop.now().workers for plan in w.plans if plan.get(CardId(LESSON)) for p, _ in w.people}
    assert on_it == ({PLAYER} if theirs else {"nest"})
    busy = went(town(made, {LESSON: 1}, facts, who=PLAYER if theirs else "nest"), 12)
    assert (craft(busy).saved, craft(busy).work.start_value) == (A_LESSON if theirs else 0, 0)
    helping = went(town(made, {LESSON: 1}, facts), 6)
    assert craft(helping).saved == (A_LESSON // 2 if theirs else 0)
    after = town(made, {}, {**facts, (Fact.DONE, LESSON): True}, economy=busy.economy)
    after.run(after.economy.time + 1)
    assert now(after).top == tops


def sharpens(meant: Meant | None, head_start: int | None = None) -> Effect:
    return Effect(EffectId("sharp"), On.SPEED, "craft", Do.TIMES, Fraction(2), Per.STANDING, None, (SkillTarget(CRAFT),),
                  meant=meant, head_start=head_start)


@pytest.mark.parametrize(("meant", "head_start", "hours"), [(Meant.LEARNING, None, 8), (None, None, 4), (Meant.LEARNING, 24, 4)])
def test_a_speed_rate_in_learning_makes_the_levels_come_faster(meant: Meant | None, head_start: int | None, hours: int) -> None:
    """`in: learning` is about levels. Without it the rate is how fast the work goes, and one with a head start gives nothing before it has hours saved."""
    made = small(lift("a"), sharpens(meant, head_start), cards=(CARVE,))
    assert craft(went(town(made, {"carve": 1}), 4)).work.start_value == hours * HOUR


@pytest.mark.parametrize(("card_on", "held", "sized"), [(LESSON, 12, 38), ("carve", 24, 76)])
def test_a_head_start_is_capped_and_pays_as_twice_the_pace_when_the_next_part_opens(card_on: str, held: int, sized: int) -> None:
    """A lesson's hours, or those a head start takes past the top. The head start's are paid once."""
    made = small(lift("a"), lift("b", seen("later"), sized), sharpens(Meant.LEARNING, 24), cards=(lesson(PersonTarget(PLAYER), 40), CARVE))
    if card_on == LESSON:
        made = small(lift("a"), lift("b", seen("later"), sized), cards=(lesson(PersonTarget(PLAYER), 40), CARVE))
        start = replace(holding(), skills={CRAFT: Learned(work=replace(Learned().work, start_value=19 * HOUR), lifts=(EffectId("a"),))})
        loop = went(town(made, {LESSON: 1}, economy=start), 20)
    else:
        loop = went(town(made, {"carve": 1}), 19 + 30)
    assert (craft(loop).saved, now(loop).level) == (held * HOUR, 4)
    opened = town(made, {"carve": 1}, {**OPEN, (Fact.SEEN, "later"): True}, economy=loop.economy)
    assert went(opened, 1) and (now(opened).level, now(opened).pace, craft(opened).saved) == (4, 2, 0)
    assert craft(went(opened, held - 1)).work.start_value == (19 + 2 * held) * HOUR and now(opened).pace == 1
    assert craft(went(opened, 6)).work.start_value == (19 + 2 * held + 6) * HOUR
    if card_on == "carve":
        went(opened, sized)
        assert (craft(opened).spent, craft(opened).saved, craft(opened).work.start_value) == (True, 0, (19 + sized) * HOUR)


@pytest.mark.parametrize("head_start", [None, 24])
def test_one_mix_for_thirty_days_comes_to_the_same_with_one_visit_and_with_many(head_start: int | None) -> None:
    """The next part opens on the tenth day, and a lesson that goes on is in the mix all along, or a head start fills and is paid."""
    going = replace(lesson(PersonTarget(PLAYER), 5), stages=None)
    rates = (sharpens(Meant.LEARNING, head_start),) if head_start else ()
    made = small(lift("a"), lift("b", seen("later"), 60), rate("room", On.CAP, "spoons", 9_999, Per.STANDING), *rates, cards=(going, CARVE),
                 stores=("spoons",))
    shares = {"carve": Fraction(3, 11)} | ({} if head_start else {LESSON: Fraction(1, 7)})

    def played(looks: tuple[int, ...]) -> Economy:
        economy = holding()
        for stop in sorted({*looks, *range(DAY, 31 * DAY, DAY)}):
            facts: dict[Name, Value] = {**OPEN, (Fact.SEEN, "later"): economy.time >= 10 * DAY}
            loop = through(town(made, shares, facts, economy=economy), stop)
            economy = dawn(loop.economy, made, facts_of(made, facts), frozenset(), 1).economy if stop % DAY == 0 else loop.economy
        return economy
    once, often = played(()), played(tuple(range(7_001, 30 * DAY, 7_001)))
    assert there(once, "spoons") > 200 and once.stores == often.stores and once.skills == often.skills
    learned = once.skills[CRAFT]
    assert len(learned.lifts) == 2 and learned.ahead == 0 and learned.work.start_value > 40 * HOUR
    assert (learned.saved, learned.spent) == ((0, True) if head_start else (A_LESSON, False))
