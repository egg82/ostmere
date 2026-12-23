"""EN40 from end to end: a card finishes in the economy, the story marks it as that party left it, and the economy pays."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.cards import AddTo, ByParty, Card, Mark, Outcome, Setting, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.effects import CardTarget, Effect, On, Per
from ashfall_app.design.ids import OutcomeId, PersonId, StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.cards import send
from ashfall_app.economy.state import Economy, Finished
from ashfall_app.economy.steps import apply
from ashfall_app.economy.went import went
from ashfall_app.engine.core.ids import CardId
from ashfall_app.story.state import Finish, Since, Story
from ashfall_app.story.steps import Told, card_done
from tests.economy.small import HOUR, OPEN, begun, card, rate, small, there
from tests.economy.towns import facts_of, holding
from tests.game.late_save import small_save

JOB = CardId("job")
WAY, SHUT, TOLD, NEAR = StateId("way"), StateId("shut"), StateId("told"), StateId("near")
PARTY = ByParty((Case(ALWAYS, 2),), 1, (PersonId("a"), PersonId("b")), (), ALWAYS, ())
EMPTY: Story = replace(small_save().story, states={}, fixed={}, owed=(), since={}, asked={})


def paid(name: str, amount: int, per: Per = Per.ONCE, when: Atom | None = None) -> Effect:
    made = rate(name, On.YIELD, "ore", amount, per, when=when or ALWAYS)
    return replace(made, each=(CardTarget(JOB),)) if per is Per.EACH else made


def job(**more: Any) -> Card:
    """The first mark reads the setting and shuts it. The next ones read it as shut."""
    marks = (Mark(Atom(Fact.STATE, "way", Op.IS, "deep"), {WAY: SetTo("shut"), NEAR: AddTo(1)}),
             Mark(Atom(Fact.STATE, "way", Op.IS, "shut"), {TOLD: SetTo("deep")}),
             Mark(Atom(Fact.STATE, "way", Op.IS, "near"), {TOLD: SetTo("near")}),
             Mark(Atom(Fact.SENT, "job", Op.IS, "a"), {NEAR: AddTo(1)}))
    pays = ((paid("shut", 5, when=Atom(Fact.STATE, "told", Op.IS, "deep")), None), (paid("near", 2, when=Atom(Fact.STATE, "told", Op.IS, "near")), None))
    whole: dict[str, Any] = dict(doer=PARTY, hours_out=(Case(ALWAYS, 12),), marks=marks, pays=pays,
                                    settings=(Setting(WAY, (Case(ALWAYS, ("near", "deep", "shut")),)),))
    return replace(card("job"), **{**whole, **more})


def town_of(made: Card) -> Catalogue:
    kinds = {WAY: StateKind.CHOICE, TOLD: StateKind.CHOICE, NEAR: StateKind.COUNT}
    states = {name: StateDef(name, kind, ("near", "deep", "shut") if kind is StateKind.CHOICE else (), None, None) for name, kind in kinds.items()}
    return replace(small(*(e for e, _ in made.pays), cards=(made,)), states=states)


def told(catalogue: Catalogue, done: Finished, facts: Mapping[Name, Value], story: Story = EMPTY) -> Told:
    now = {**facts, (Fact.STAGE, "job"): done.stage}
    return card_done(story, catalogue, facts_of(catalogue, now), Finish(done.card, done.stage, done.outcome, done.at), Since(1, 1),
                     went(done.card, done.trip, done.settings))


def gone(catalogue: Catalogue, left: str, home: str, *people: str) -> tuple[Economy, Finished]:
    """They leave with the setting at `left`, and it stands at `home` by the time they are back."""
    out = begun(send(holding(), JOB, tuple(PersonId(p) for p in people)), catalogue, {**OPEN, (Fact.STATE, "way"): left}, out=12)
    assert out.run(HOUR) is None
    back = begun(out.economy, catalogue, {**OPEN, (Fact.STATE, "way"): home}, out=12)
    done = back.run(20 * HOUR)
    assert done is not None
    return back.economy, done


@pytest.mark.parametrize(("people", "left", "home", "says", "count", "ore"),
                         [(("a",), "deep", "near", {WAY: "shut", TOLD: "deep", NEAR: 2}, 2, 5),
                          (("b", "c"), "near", "deep", {TOLD: "near"}, 0, 2)])
def test_two_parties_are_marked_as_they_left_and_paid_once(people: tuple[str, ...], left: str, home: str, says: Mapping[StateId, Value],
                                                           count: int, ore: int) -> None:
    catalogue = town_of(job())
    economy, done = gone(catalogue, left, home, *people)
    after = told(catalogue, done, {**OPEN, (Fact.STATE, "way"): home})
    assert dict(after.story.states) == says and (after.story.states.get(NEAR) or 0) == count
    assert [f.card for f in after.story.owed] == [JOB] and after.story.since == {"job": Since(1, 1)}
    facts = {**OPEN, **{(Fact.STATE, str(s)): v for s, v in after.story.states.items()}}
    economy = apply(economy, catalogue, facts_of(catalogue, facts), tuple(a for a in after.asks if isinstance(a, Effect))).economy
    assert there(economy, "ore") == ore
    later = begun(economy, catalogue, facts, out=12)
    assert later.run(later.economy.time + 20 * HOUR) is None and there(later.economy, "ore") == ore


def test_each_stage_pays_its_own_and_marks_wait_for_the_last() -> None:
    pays = ((paid("each", 1, Per.EACH), None), (paid("second", 10), 2), (paid("last", 100), None))
    made = job(stages=3, pays=pays, marks=(Mark(ALWAYS, {TOLD: SetTo("near")}),))
    catalogue = town_of(made)
    said = [told(catalogue, Finished(JOB, n, n, n == 3, None, None), OPEN) for n in (1, 2, 3)]
    assert [[str(a.id) for a in t.asks if isinstance(a, Effect)] for t in said] == [["each"], ["each", "second"], ["each", "last"]]
    assert [dict(t.story.states) for t in said] == [{}, {}, {TOLD: "near"}]


def test_marks_and_pays_read_what_the_outcome_set() -> None:
    won, lost = (Outcome(OutcomeId(n), ALWAYS, (Case(ALWAYS, Fraction(1, 2)),), {WAY: SetTo(way)}) for n, way in (("won", "deep"), ("lost", "near")))
    catalogue = town_of(job(outcomes=(won, lost)))
    for outcome, ends in (("won", "deep"), ("lost", "near")):
        done = Finished(JOB, 1, 9, True, None, OutcomeId(outcome), {WAY: "shut"})
        assert told(catalogue, done, OPEN).story.states[TOLD] == ends
