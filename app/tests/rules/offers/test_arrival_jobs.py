"""Week eight's four asks on the countdown (docs/design/weeks/week-eight-plan.md, item 10, part c), on
fixtures/arrivals/arrivalask.toml merged onto the opening alone: four offers of no kind, shown one at a time on the ask
countdown after the last answer, one waiting on a fact of its own; each yes queues a hands one-off and each no says a line
of its own and keeps an echo after its wait. Each refusal is the fixture edited, beside the control that loads."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, AnswerId, AnswerOffer, OfferId, Rules, Save, StoreId, TapCard, Unlock, UnlockKind, advance,
    advance_logged, decide, decide_logged, new_save, view,
)
from ashfall_app.rules.schema import OPENING, load_opening, to_rules

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "arrivals" / "arrivalask.toml"
HOUR = 3600
NEWS = 50 * HOUR
"""When the fact the third job waits on stands (the fixture's `t_news_in`)."""
JOBS = ("t_j1", "t_j2", "t_j3", "t_j4")


@pytest.fixture(scope="module")
def rules() -> Rules:
    return to_rules(load_opening(OPENING, (FIXTURE,)))


def shown(s: Save, r: Rules) -> set[str]:
    return {str(o.offer) for o in view(s, r).offers if o.answer is None and str(o.offer) in JOBS}


def answer(s: Save, r: Rules, job: str, which: str) -> Save:
    return decide(s, r, s.time, AnswerOffer(OfferId(job), AnswerId(f"{job}_{which}")))


def items(s: Save, store: str) -> int:
    return next(st.segment.start_value for st in s.stores if st.store == StoreId(store)) // Q


def queued(s: Save) -> list[str]:
    return [str(e.verb.card) for e in s.queue if isinstance(e.verb, TapCard)]


def test_the_asks_come_one_at_a_time_each_after_the_countdown_the_last_answer_filled(rules: Rules):
    s = advance(new_save(rules), rules, HOUR)
    assert shown(s, rules) == {"t_j1"}
    s = answer(s, rules, "t_j1", "no")
    assert shown(advance(s, rules, s.time + 11 * HOUR), rules) == set(), "twelve hours, not eleven"
    assert shown(advance(s, rules, s.time + 12 * HOUR), rules) == {"t_j2"}


def test_the_third_waits_for_its_fact_as_well_as_the_countdown_and_the_second(rules: Rules):
    s = advance(new_save(rules), rules, HOUR)
    for job in ("t_j1", "t_j2"):
        s = answer(advance(s, rules, s.time + 12 * HOUR), rules, job, "no")
    assert s.time < NEWS - 12 * HOUR, "control: the second was answered well before the fact stands"
    assert shown(advance(s, rules, NEWS - 1), rules) == set()
    assert shown(advance(s, rules, NEWS), rules) == {"t_j3"}
    late = answer(advance(s, rules, NEWS + 13 * HOUR), rules, "t_j3", "no")
    assert shown(advance(late, rules, late.time + 12 * HOUR), rules) == {"t_j4"}


def test_a_later_ask_never_shows_before_the_earlier_is_answered_however_long_the_wait(rules: Rules):
    s = advance(new_save(rules), rules, 100 * HOUR)
    assert shown(s, rules) == {"t_j1"}


def test_a_yes_queues_its_one_off_and_the_one_off_pays_what_it_names(rules: Rules):
    s = answer(advance(new_save(rules), rules, HOUR), rules, "t_j1", "yes")
    assert queued(s) == ["t_job1"] and Unlock(UnlockKind.CARD, "t_job1") in s.unlocked
    done = advance(s, rules, s.time + 900 + HOUR)
    assert items(done, "t_haul") - items(s, "t_haul") == 1 and queued(done) == []


def test_a_no_queues_nothing_says_its_own_line_and_keeps_its_echo_after_the_wait(rules: Rules):
    before = advance(new_save(rules), rules, HOUR)
    step = decide_logged(before, rules, before.time, AnswerOffer(OfferId("t_j1"), AnswerId("t_j1_no")))
    s = step.save
    assert [x.key for x in step.lines] == ["t_l_j1_no"]
    assert queued(s) == [] and Unlock(UnlockKind.CARD, "t_job1") not in s.unlocked
    assert "t_j1_no" not in {m.source for m in s.modifiers}, "nothing kept the moment it is answered"
    late = advance_logged(s, rules, s.time + 9 * HOUR)
    assert "t_l_echo_j1" in [x.key for x in late.lines] and "t_j1_no" in {m.source for m in late.save.modifiers}


def test_each_ask_has_its_own_no_line_and_its_own_yes_line(rules: Rules):
    o = load_opening(OPENING, (FIXTURE,))
    lines = {a.id: tuple(a.outcome.line_keys) for x in o.offers if x.id in JOBS for a in x.answers}
    assert len(lines) == 8 and len(set(lines.values())) == 8


@pytest.mark.parametrize(("name", "message", "edits"), [
    ("a gate that reads a store nothing makes", "t_nowhere",
     (('id = "t_j2"\ntext_key = "t_o_j2"\ngate = { test = "at_most", subject_kind = "store", id = "t_wait", value = 0 }',
       'id = "t_j2"\ntext_key = "t_o_j2"\ngate = { test = "at_most", subject_kind = "store", id = "t_nowhere", value = 0 }'),)),
])
def test_the_loader_refuses(tmp_path: Path, name: str, message: str, edits: tuple[tuple[str, str], ...]):
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    with pytest.raises(ValueError, match=message):
        load_opening(OPENING, (path,))
