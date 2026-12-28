"""EN60 and EN61 on the real sheets."""
from itertools import pairwise

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, Effect, PersonTarget, StateTarget
from ashfall_app.design.evaluate import reads
from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import StateId
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.skills.pupils import sharper_of
from ashfall_app.economy.skills.tops import NEW, lift_of, reach, steps
from ashfall_app.engine.core.ids import SkillId
from ashfall_app.game.api import new_save
from tests.economy.small import DAY


def of_a_lesson(effect: Effect) -> bool:
    return any(isinstance(who, StateTarget | PersonTarget) for who in effect.within)


def by_skill(made: Catalogue) -> dict[SkillId, list[Effect]]:
    out: dict[SkillId, list[Effect]] = {}
    for effect in plan_of(made).lifts:
        if skill := lift_of(effect):
            out.setdefault(skill, []).append(effect)
    return out


def test_each_skills_tops_come_in_story_order(made: Catalogue) -> None:
    """Every skill that a card asks for has tops, each a size of its own and each past the one before."""
    order = {s.id: n for n, s in enumerate(made.stretches)}
    tops = by_skill(made)
    assert {case.value for c in made.cards.values() for case in c.skill if case.value} - {SkillId("none")} == tops.keys()
    for lifts in tops.values():
        at = [order[of] for e in lifts for of in order if e.id.startswith(f"{of}/")]
        assert len(at) == len(lifts) and all(a <= b for a, b in pairwise(at))
        assert all(steps(e) and min(steps(e)) > 0 for e in lifts)
        assert [e.op for e in lifts[1:]] == [Do.ADD] * (len(lifts) - 1)


def test_no_top_of_the_storys_waits_for_a_pick(made: Catalogue) -> None:
    """Which answer was given counts only for the top of a lesson, and that is for whoever had it."""
    asked = {(Fact.STATE, str(q)) for q in made.questions}
    lifts = plan_of(made).lifts
    assert sum(of_a_lesson(e) for e in lifts) > 5
    picked = {str(e.id) for e in lifts if not of_a_lesson(e) and asked & set(reads(e.when))}
    assert picked <= {"iii-9/r_mine_top_late"}, "that one waits for two answers, and takes any"


def test_each_lesson_that_asks_says_who_has_it_if_left(made: Catalogue) -> None:
    """`me` is the player, `left` in the crew is who it is where the question was left."""
    asking = [c for c in made.cards.values() if c.lesson and isinstance(c.doer, ByCrew) and isinstance(c.doer.crew, StateTarget)]
    assert len(asking) == sum(c.left is not None for c in made.cards.values()) == len(made.left_with) == 8
    for state, who in made.left_with.items():
        values = made.states[StateId(state)].values
        assert {who, "left", "me"} <= set(values)


def test_what_makes_levels_come_faster_says_so_and_nothing_else_does(made: Catalogue) -> None:
    """Ruling 446. One with a head start is not one of them: it pays out of its store."""
    assert {s: [str(e.id) for e in rates] for s, rates in sharper_of(made).items()} == {SkillId("arcana"): ["iv-2/r_arcana_sharper", "iv-6/r_years_teach"]}


def test_a_new_save_has_every_skill_at_level_1(made: Catalogue) -> None:
    """As main starts them: the first level that is reached is the second."""
    skills = new_save(made, 7, DAY).economy.skills
    assert {reach(skills.get(skill, NEW), made.effects).level for skill in by_skill(made)} == {1}
