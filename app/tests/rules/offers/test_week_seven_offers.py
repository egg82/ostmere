"""Week seven's arrival offer and first two jobs (docs/design/weeks/week-seven-plan.md, items 10 and 11), on the shipped
rules and a save written to stand at the moment each is wanted: o_hammer shows only once the forge's hours, the
table's meals and B30 all stand, each answer joins the same four and keeps its own sourced entries; the jobs ride the shared countdown in
order, a yes shows its one-off and a no keeps its echo. Ids only (CLAUDE.md, "Never spoil the owner")."""
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, AnswerId, AnswerOffer, CardId, OfferId, RateRef, Rules, Save, StoreId, TapCard, Unlock, UnlockKind,
    WorkRef, advance, decide, new_save, view,
)
from ashfall_app.rules.schema import load_opening, to_rules

HOUR = 3600
FOUR = ("n34", "n35", "n36", "n37")
B30 = Unlock(UnlockKind.FEATURE, "chamber_seen")
WEEK_SIX_LAST = Unlock(UnlockKind.ANSWERED, "j_tracker_water")
MEALS = Unlock(UnlockKind.FEATURE, "hammer_meals")
"""The table's meals past O-hammer's mark, as day forty-four's t_hammer_meals gives it."""
COUNTDOWN = Unlock(UnlockKind.ACTION, "ask_wait")
"""The shared countdown (day nine's): each answer fills it with 24 and it drains 2 an hour, so twelve hours."""


@pytest.fixture(scope="module")
def rules() -> Rules:
    return to_rules(load_opening())


def stand(r: Rules, *, forge: int = 72, unlocks: tuple[Unlock, ...] = (B30, WEEK_SIX_LAST, MEALS)) -> Save:
    """A fresh save holding `forge` hours on the forge's clock, the given unlocks, and an hour of play so the offers that stand are shown."""
    s = new_save(r)
    s = replace(s, unlocked=s.unlocked + unlocks + (COUNTDOWN,),
                stores=tuple(replace(st, segment=replace(st.segment, start_value=forge * Q)) if st.store == StoreId("forge_clock") else st
                             for st in s.stores))
    return advance(s, r, HOUR)


def shown(s: Save, r: Rules) -> set[str]:
    return {str(o.offer) for o in view(s, r).offers if o.answer is None}


def answer(s: Save, r: Rules, offer: str, which: str) -> Save:
    return decide(s, r, s.time, AnswerOffer(OfferId(offer), AnswerId(which)))


def sources(s: Save) -> set[str]:
    return {m.source for m in s.modifiers}


def items(s: Save, store: str) -> int:
    return next(st.segment.start_value for st in s.stores if st.store == StoreId(store)) // Q


def targets(s: Save, source: str) -> set[str]:
    """The cards and runners the modifiers kept under `source` act on."""
    return {m.target.card if isinstance(m.target, WorkRef) else str(m.target.runner) for m in s.modifiers
            if m.source == source and isinstance(m.target, (WorkRef, RateRef))}


def test_o_hammer_shows_only_with_the_forge_hours_the_meals_and_b30(rules: Rules):
    assert "o_hammer" in shown(stand(rules), rules), "control: it shows when all three stand"
    assert "o_hammer" not in shown(stand(rules, unlocks=(B30, WEEK_SIX_LAST)), rules)
    assert "o_hammer" not in shown(stand(rules, forge=71), rules)
    assert "o_hammer" not in shown(stand(rules, unlocks=(WEEK_SIX_LAST, MEALS)), rules)


@pytest.mark.parametrize("which", ["o_hammer_food", "o_hammer_build"])
def test_each_hammer_answer_joins_the_four_and_keeps_entries_sourced_to_itself(rules: Rules, which: str):
    before = stand(rules)
    s = answer(before, rules, "o_hammer", which)
    assert {u.id for u in s.unlocked if u.kind == UnlockKind.JOINED} == set(FOUR)
    assert items(s, "arrivals") - items(before, "arrivals") == 4
    kept = [m for m in s.modifiers if m.source == which]
    assert len(kept) >= 2, "the answer keeps its entries for good"
    assert {m.source for m in s.modifiers} - {m.source for m in before.modifiers} == {which}


def test_the_two_answers_keep_different_things(rules: Rules):
    food = answer(stand(rules), rules, "o_hammer", "o_hammer_food")
    build = answer(stand(rules), rules, "o_hammer", "o_hammer_build")
    assert "smoke_catch" in targets(food, "o_hammer_food") and "smoke_catch" not in targets(build, "o_hammer_build")
    assert "walk_hill" in targets(build, "o_hammer_build") and "walk_hill" not in targets(food, "o_hammer_food")


def test_the_first_job_waits_for_the_last_of_week_six_and_b30(rules: Rules):
    assert "j_deep_rope" in shown(stand(rules), rules), "control: it shows on the countdown at once"
    assert "j_deep_rope" not in shown(stand(rules, unlocks=(B30,)), rules)
    assert "j_deep_rope" not in shown(stand(rules, unlocks=(WEEK_SIX_LAST,)), rules)


@pytest.mark.parametrize("which", ["j_deep_rope_yes", "j_deep_rope_no"])
def test_the_second_job_follows_the_first_once_the_countdown_has_run(rules: Rules, which: str):
    s = stand(rules)
    assert "j_forge_hood" not in shown(s, rules), "control: not before the first is answered"
    s = answer(s, rules, "j_deep_rope", which)
    assert shown(s, rules) & {"j_forge_hood", "j_deep_rope"} == set(), "the countdown holds the next ask back"
    s = advance(s, rules, s.time + 11 * HOUR)
    assert "j_forge_hood" not in shown(s, rules), "still counting an hour before it runs out"
    s = advance(s, rules, s.time + 2 * HOUR)
    assert "j_forge_hood" in shown(s, rules) and "j_deep_rope" not in shown(s, rules)


def test_a_yes_shows_its_one_off_and_the_one_off_pays(rules: Rules):
    s = answer(stand(rules), rules, "j_deep_rope", "j_deep_rope_yes")
    assert Unlock(UnlockKind.CARD, "deep_rope") in s.unlocked
    done = advance(decide(s, rules, s.time, TapCard(CardId("deep_rope"))), rules, s.time + 900 + HOUR)
    assert items(done, "cord") - items(s, "cord") == 2
    assert "j_deep_rope_no" not in sources(s)


def test_a_no_has_no_one_off_and_keeps_its_echo_after_the_wait(rules: Rules):
    s = answer(stand(rules), rules, "j_deep_rope", "j_deep_rope_no")
    assert Unlock(UnlockKind.CARD, "deep_rope") not in s.unlocked
    assert "j_deep_rope_no" not in sources(s), "nothing kept the moment it is answered"
    later = advance(s, rules, s.time + 9 * HOUR)
    assert "j_deep_rope_no" in sources(later)
