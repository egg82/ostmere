"""Questions that are open and answers that can still be changed (SC17 to SC21)."""
from collections.abc import Iterable
from fractions import Fraction

from ...design.effects import Effect
from ...design.records import Slot
from ...economy.changes import claimed
from ...engine.core.ids import LineKey, StoreId
from ...story import questions
from ...story.questions import Choice, Shown
from ..actions import Refusal
from ..answers import refused
from ..calendar import DAY
from ..views.choices import AnswerView, QuestionView
from .desk import Desk


def asked(d: Desk) -> tuple[QuestionView, ...]:
    """While a scene is unread, an answer that never was changeable before it can't be told from one that was, so none is shown."""
    return tuple(_question(d, q) for q in questions.shown(d.work) if q.asked is not None or not d.held)


def reasons(d: Desk, refusals: Iterable[Refusal]) -> dict[LineKey, str]:
    """By the key that a refusal has, which is the line's first version (389), the words of the version that holds."""
    return {r.line: d.line(r.line) for r in refusals if r.line is not None}


def _question(d: Desk, shown: Shown) -> QuestionView:
    q, on = shown.question, shown.asked
    taken = {*((q.told,) if q.told else ()), *((q.holds,) if q.holds else ()), *(k for a in (*q.answers, *q.changes) for k in a.card),
             *(case.value for a in (*q.answers, *q.changes) for case in a.greys)}
    own = questions_lines(d, f"card:{q.id}", {d.words.seats[k] for k in taken if k in d.words.seats})
    first = on.first.dawn if on else d.save.story.answered[q.id].at.dawn if q.id in d.save.story.answered else 0
    return QuestionView(
        question=q.id, lines=own, answers=tuple(_answer(d, c) for c in shown.choices), told=d.line(q.told) if q.told else None, change=on is None,
        asks=tuple(p for p in q.who if p in d.met), place=q.place, about=None, asked_at=max(0, d.save.calendar.first_dawn + (first - 1) * DAY),
        new=q.id not in d.real.page.looked.questions, again=on is not None and on.again, holds=d.line(q.holds) if q.holds else None,
        soon=q.left is not None and q.left.soon, links=())


def questions_lines(d: Desk, where: str, taken: set[tuple[Slot | str, Fraction]]) -> tuple[str, ...]:
    """What the card says besides its buttons and the lines that the record names."""
    return tuple(d.text(line) for line in questions.versions(d.catalogue, where, d.facts) if (where, line.seq) not in taken and line.text)


def _answer(d: Desk, choice: Choice) -> AnswerView:
    lines = tuple(_worded(d, key) for key in choice.answer.card)
    due = d.known.due(choice.cost, d.facts)
    cost: tuple[tuple[StoreId, int, int], ...] = tuple((store, n, d.known.store(store, d.facts).stock) for store, n in due.items())
    return AnswerView(choice.answer.id, lines, refused(choice, d.known, d.facts), cost, _hours(d, choice.cost), tuple((None, x) for x in lines[1:]), choice.stands)


def _worded(d: Desk, key: LineKey) -> str:
    words = d.line(key)
    if not words:
        raise ValueError(f"no version of {key} holds, and a button and its text always have one")
    return words


def _hours(d: Desk, cost: tuple[Effect, ...]) -> int:
    """What giving it would leave owed, as the economy would write it down."""
    had = len(d.at.town.economy.claims)
    return sum(owed.whole for effect in cost for owed in claimed(d.at.town, effect).claims[had:])
