"""EN60 and EN61 on the real sheets."""
from itertools import pairwise

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, Effect, PersonTarget, StateTarget
from ashfall_app.design.evaluate import reads
from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import StateId
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.skills.pupils import LEFT, LESSONS, SHARPER, THE_PLAYER
from ashfall_app.economy.skills.tops import lift_of, steps
from ashfall_app.engine.core.ids import SkillId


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


def test_the_tables_of_lessons_name_what_is_there(made: Catalogue) -> None:
    doers = [made.cards[name].doer for name in LESSONS]
    asking = {doer.crew.state for doer in doers if isinstance(doer, ByCrew) and isinstance(doer.crew, StateTarget)}
    assert asking == LEFT.keys()
    for state, who in LEFT.items():
        values = made.states[StateId(state)].values
        assert who in values and "left" in values and THE_PLAYER & set(values)
    assert all(name in made.effects for names in SHARPER.values() for name in names)
