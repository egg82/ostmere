"""Each question of a catalogue, with its own conditions, in a save made for it: opened, given each answer, left, asked again, changed."""
from collections.abc import Callable, Iterator

from ashfall_app.design.cards import SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.records import Answer, Question
from ashfall_app.story import questions
from ashfall_app.story.reading import Working
from ashfall_app.story.state import Reply
from tests.story.whens.saves import Made, found
from tests.story.whens.solver import Either, Goal, Is, Solver, Wanted


def _unasked(question: Question) -> tuple[Wanted, ...]:
    return Goal(question.when), Is(question.id, lambda v: v is None)


def _asked(save: Made, question: Question) -> Working | None:
    work = save.on(0)
    questions.asked(work)
    return work if question.id in work.story.asked else None


def opens(save: Made, question: Question) -> bool:
    return _asked(save, question) is not None


def answers(save: Made, question: Question, each: Answer) -> bool:
    work = _asked(save, question)
    if work is None or not any(c.answer is each and c.can for c in questions.choices(work, question)):
        return False
    questions.answer(work, question, each.id)
    done = work.story.answered[question.id]
    return question.id not in work.story.asked and done.answer == each.id and (done.reply is Reply.NO) == each.refuses


def leaves(save: Made, question: Question) -> bool:
    """Seen today, there tomorrow, and gone the day after. A `soon` one is gone as soon as somebody looks in again."""
    assert question.left is not None
    work = _asked(save, question)
    if work is None:
        return False
    story = questions.seen(work.story, (question.id,), work.now)
    for day in (0,) if question.left.soon else (1, 2):
        if question.id not in story.asked:
            return False
        work = save.on(day, story)
        work.settle()
        questions.passed_over(work, False)
        story = work.story
    return question.id in story.answered and story.answered[question.id].reply is Reply.LEFT


def changes(save: Made, question: Question, each: Answer) -> bool:
    work = save.on(0)
    work.settle()
    if not any(c.answer is each and c.can for c in questions.choices(work, question)):
        return False
    questions.answer(work, question, each.id)
    return work.story.answered[question.id].changed


def asks_again(save: Made, question: Question) -> bool:
    work = _asked(save, question)
    return work is not None and work.story.asked[question.id].again


def _differs(each: Answer) -> Either:
    """One of its plain values isn't so now."""
    def other(value: object) -> Is:
        return Is(name, lambda now: now != value)
    ways = list[tuple[Wanted, ...]]()
    for name, to in each.sets.items():
        if isinstance(to, SetTo):
            ways.append((other(to.value),))
    return Either(tuple(ways))


def missing(made: Catalogue, some: tuple[Question, ...]) -> Iterator[str]:
    """What no save was found for, by question and what was tried."""
    solver = Solver(made)

    def tried(question: Question, does: Callable[[Made], bool], *goals: Wanted) -> bool:
        return any(does(save) for save in found(solver, question, *goals))
    for q in some:
        first = _unasked(q)
        settled = Is(q.id, lambda v, ids=frozenset({*(str(a.id) for a in q.answers), *(("left",) if q.left else ())}): v in ids)
        if not tried(q, lambda s, q=q: opens(s, q), *first):
            yield f"{q.id} opens"
        for a in q.answers:
            if not tried(q, lambda s, q=q, a=a: answers(s, q, a), *first, Goal(a.when)):
                yield f"{q.id}={a.id}"
        if q.left is not None and not tried(q, lambda s, q=q: leaves(s, q), *first):
            yield f"{q.id}=left"
        for n, c in enumerate(q.changes):
            if not tried(q, lambda s, q=q, c=c: changes(s, q, c), settled, Goal(q.until), Goal(c.when), _differs(c)):
                yield f"{q.id}>{c.id} ({n})"
        if q.again is not None and not tried(q, lambda s, q=q: asks_again(s, q), settled, Goal(q.again)):
            yield f"{q.id} again"
