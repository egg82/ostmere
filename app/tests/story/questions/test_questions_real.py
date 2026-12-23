"""The questions of the real catalogue, by id only."""
import json
from collections import Counter
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Condition, Fact, Join, Not
from ashfall_app.design.evaluate import reads
from ashfall_app.design.records import Answer, Move, Question, Slot
from ashfall_app.engine.core.ids import OfferId
from ashfall_app.story import questions
from ashfall_app.story.state import Reply
from tests.design.design_sheets import SHEETS
from tests.story.questions.asking import give, gone_past, is_open, on_screen, reading, see
from tests.story.small import look, new


def parts(when: Condition) -> tuple[Condition, ...]:
    return when.parts if isinstance(when, Join) and when.every else (when,)


def free(question: Question) -> Question:
    """The same question with nothing asked of the story: what it does, and not when."""
    def always(answers: tuple[Answer, ...]) -> tuple[Answer, ...]:
        return tuple(replace(a, when=ALWAYS) for a in answers)
    return replace(question, when=ALWAYS, until=ALWAYS, again=None if question.again is None else ALWAYS,
                   answers=always(question.answers), changes=always(question.changes))


def alone(made: Catalogue, question: Question) -> Catalogue:
    """With no rule that stops, which every step would try, and no lines but those of records: no stretch is open to say the rest."""
    states = {name: state for name, state in made.states.items() if state.fixed is None}
    lines = {where: group for where, group in made.lines.items() if not isinstance(where, Slot)}
    return replace(made, beats={}, questions={question.id: question}, stretches=(), states=states, lines=lines)


def test_en27_open_never_counts_against_one_on_screen(made: Catalogue) -> None:
    """Each `open:` that a question's own `when` reads, read by a question that asks nothing else."""
    pairs = [(q, name) for q in made.questions.values() for name in sorted(n for fact, n in reads(q.when) if fact is Fact.OPEN and n != q.id)]
    assert len(pairs) > 40
    for q, other in pairs[:12]:
        book = alone(made, replace(free(q), when=Not(is_open(other))))
        save = look(new(book), book).save
        both = replace(book, questions={**book.questions, OfferId(other): free(made.questions[OfferId(other)])})
        assert on_screen(look(save, both).save) == [q.id, other]


def test_en28_en29_en31_every_question_is_left_as_its_sheet_says(made: Catalogue) -> None:
    found = Counter[str]()
    for q in made.questions.values():
        book = alone(made, replace(free(q), again=None))
        save = see(look(new(book), book).save)
        same_day, next_day = look(save, book).save, gone_past(save, book).save
        soon = q.left is not None and q.left.soon
        assert (on_screen(same_day) == [], on_screen(next_day) == []) == (soon, q.left is not None), q.id
        if q.left is not None:
            assert next_day.story.answered[q.id].reply is Reply.LEFT
        found["never" if q.left is None else "soon" if soon else "left"] += 1
    assert min(found.values()) >= 10 and len(found) == 3, found


def test_en29_every_outcome_has_a_reaction(made: Catalogue) -> None:
    outcomes = [f"{q.id}={name}" for q in made.questions.values() for name in (*(a.id for a in q.answers), *(("left",) if q.left else ()))]
    outcomes += [f"{q.id}>{a.id}" for q in made.questions.values() for a in q.changes]
    assert [where for where in outcomes if not made.lines.get(where)] == []


@pytest.mark.parametrize("part", (0, 1, 2))
def test_en30_every_answer_can_be_given_and_every_change_made(made: Catalogue, part: int) -> None:
    given = changed = 0
    assert sum(len(q.answers) for q in made.questions.values()) > 700
    mine = tuple(made.questions.values())[part::3]
    never = {name: replace(b, when=Not(ALWAYS)) for name, b in made.beats.items()}
    for q in mine:
        book = replace(alone(made, replace(free(q), again=None)), beats=never)
        save = look(new(book), book).save
        for a in q.answers:
            after, told = give(save, book, q.id, a.id)
            assert after.story.answered[q.id].reply is (Reply.NO if a.refuses else Reply.YES)
            assert {m.store for m in a.gives if m.when == ALWAYS} <= {m.store for m in told.asks if isinstance(m, Move)}
            given += 1
            for c in questions.choices(reading(after, book), book.questions[q.id]):
                if c.can:
                    assert give(after, book, q.id, c.answer.id)[0].story.answered[q.id].changed
                    changed += 1
    assert given == sum(len(q.answers) for q in mine) and changed > 100


def test_en33_every_list_of_costs_ends_in_always(made: Catalogue) -> None:
    costs = [(q.id, c) for q in made.questions.values() for c in
             (*(a.cost for a in (*q.answers, *q.changes)), *((q.left.cost,) if q.left else ()))]
    assert len(costs) > 1000 and any(len(c) > 1 for _, c in costs)
    assert [name for name, c in costs if c[-1].when != ALWAYS] == []


def test_en34_what_a_stretch_closes_carries_the_bar_everywhere(made: Catalogue) -> None:
    seen = Counter[str]()
    for path in SHEETS.glob("*/stretch.json"):
        for entry in json.loads(path.read_text(encoding="utf-8")).get("closes", ()):
            offers = [made.questions[name] for name in entry.get("offers", ())]
            if not offers:
                continue
            shared = {p for p in parts(offers[0].until) if isinstance(p, Not) and all(p in parts(q.until) for q in offers)}
            assert shared, "no bar is common to all that it closes"
            for q in offers:
                assert shared <= set(parts(q.when)) and (q.again is None or shared <= set(parts(q.again))), q.id
                seen[path.parent.name] += 1
    assert len(seen) >= 5 and sum(seen.values()) > 800, seen
