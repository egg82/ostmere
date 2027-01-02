"""Questions that are open and answers that can still be changed (SC17 to SC21)."""
from collections.abc import Container, Iterable, Iterator
from fractions import Fraction

from ...design.effects import CardTarget, Effect, PersonTarget, PlaceTarget, StoreTarget
from ...design.ids import PLAYER, ROW_OF, PersonId
from ...design.records import Question, Slot
from ...design.sum_language import Ref, nodes
from ...economy.changes import claimed
from ...economy.state import Claim
from ...engine.core.ids import LineKey, StoreId
from ...story import questions
from ...story.lines import BY_SHARE, UNKNOWN
from ...story.questions import Choice, Shown
from ..actions import Refusal, Why
from ..answers import refused, starts
from ..told import Beside, LinkTo
from ..views.book import Decided
from ..views.choices import AnswerView, QuestionView, StartsView
from .desk import Desk


def asked(d: Desk, there: Container[tuple[LinkTo, str]]) -> tuple[QuestionView, ...]:
    """While a scene is unread, an answer that never was changeable before it can't be told from one that was, so none is shown."""
    return tuple(_question(d, q, there) for q in questions.shown(d.work) if q.asked is not None or not d.held)


def _stands(q: Question, there: Container[tuple[LinkTo, str]]) -> Beside:
    """On what the change names while that is on screen, else with whoever asked, else on the question's place, which it always has,
    so that it can always be changed (SC85)."""
    match q.on:
        case StoreTarget(store): named = (Beside(LinkTo.STORE, store),)
        case CardTarget(card): named = (Beside(LinkTo.CARD, card),)
        case PlaceTarget(place): named = (Beside(LinkTo.PLACE, place),)
        case PersonTarget(person): named = (Beside(LinkTo.PERSON, person),)
        case None: named = ()
    tried = (*named, *(Beside(LinkTo.PERSON, p) for p in q.who))
    return next((at for at in tried if (at.to, at.id) in there), Beside(LinkTo.PLACE, q.place))


def decided(d: Desk, person: PersonId) -> Iterator[Decided]:
    """What this person asked and was given an answer to. While a scene is unread none says it can be changed, as in `asked`."""
    for q in d.catalogue.questions.values():
        if person in q.who and (answer := questions.given(d.work, q)):
            whole = _whole(d, q)
            yield Decided(q.id, _row(d, q, whole), whole, _button(d, answer.card[0]), not d.held and questions.changeable(d.work, q))


def _row(d: Desk, q: Question, whole: tuple[str, ...]) -> str:
    """The question in a closed row (SC20): what `row:<offer>` says now, else the first of the card's own, `whole`."""
    return next(iter((*d.texts(f"{ROW_OF}{q.id}"), *whole)), "")


def _whole(d: Desk, q: Question) -> tuple[str, ...]:
    """The question as its card asked it: its own lines, and `told` where it has none."""
    told = d.line(q.told) if q.told else ""
    return questions_lines(d, f"card:{q.id}", _taken(d, q)) or ((told,) if told else ())


def _button(d: Desk, key: LineKey) -> str:
    """Of one given long ago no version need hold any more, and then it is as the record first has it."""
    return d.line(key) or d.text(d.words.lines[key])


def reasons(d: Desk, refusals: Iterable[Refusal]) -> dict[LineKey, str]:
    """By the key that a refusal has, which is the line's first version (389), the words of the version that holds."""
    return {r.line: d.words.own.get(r.line) or d.line(r.line) for r in refusals if r.line is not None}


def _question(d: Desk, shown: Shown, there: Container[tuple[LinkTo, str]]) -> QuestionView:
    q, on = shown.question, shown.asked
    whole = _whole(d, q) if on is None else ()
    own = questions_lines(d, f"card:{q.id}", _taken(d, q))
    first = on.first.dawn if on else d.save.story.answered[q.id].at.dawn if q.id in d.save.story.answered else 0
    return QuestionView(
        question=q.id, lines=own, answers=tuple(_answer(d, q, c) for c in shown.choices), told=d.line(q.told) if q.told else None, change=on is None,
        asks=tuple(p for p in q.who if p in d.met), place=q.place, beside=_stands(q, there), asked_days=d.save.calendar.days - first,
        new=q.id not in d.real.page.looked.questions, again=on is not None and on.again, holds=d.line(q.holds) if q.holds else None,
        soon=q.left is not None and q.left.soon, links=(),
        row_line=_row(d, q, whole) if on is None else None, in_full=whole)


def _taken(d: Desk, q: Question) -> set[tuple[Slot | str, Fraction]]:
    """Where the lines play that the record names."""
    taken = {*((q.told,) if q.told else ()), *((q.holds,) if q.holds else ()), *(k for a in (*q.answers, *q.changes) for k in a.card),
             *(case.value for a in (*q.answers, *q.changes) for case in a.greys)}
    return {d.words.seats[k] for k in taken if k in d.words.seats}


def questions_lines(d: Desk, where: str, taken: set[tuple[Slot | str, Fraction]]) -> tuple[str, ...]:
    """What the card says besides its buttons and the lines that the record names."""
    return tuple(d.text(line) for line in questions.versions(d.catalogue, where, d.facts) if (where, line.seq) not in taken and line.text)


def _answer(d: Desk, q: Question, choice: Choice) -> AnswerView:
    """One that is greyed says why, and not what it would be."""
    lines = tuple(words for key in choice.answer.card if UNKNOWN not in (words := _worded(d, key)) or not _of_share(d, key))
    due = d.known.due(choice.cost, d.facts)
    cost: tuple[tuple[StoreId, int, int], ...] = tuple((store, n, d.known.store(store, d.facts).stock) for store, n in due.items())
    refusal = refused(choice, d.known, d.facts)
    begins = None if choice.stands or refusal and refusal.why is not Why.SHORT else starts(d.save, d.catalogue, q, choice, d.at.town, d.seam)
    return AnswerView(choice.answer.id, lines, refusal, cost, _hours(d, choice.cost), () if choice.grey is not None and not choice.stands else tuple((None, x) for x in lines[1:]), choice.stands, bool(choice.answer.queues), choice.answer.claimed_by is None and any(c.who == PLAYER for c in _owed(d, choice.cost)),
                      begins and StartsView(tuple((store, n, d.known.store(store, d.facts).stock) for store, n in begins.takes.items()), begins.stages_left))


def _worded(d: Desk, key: LineKey) -> str:
    words = d.line(key)
    if not words:
        raise ValueError(f"no version of {key} holds, and a button and its text always have one")
    return words


def _of_share(d: Desk, key: LineKey) -> bool:
    sums = (d.catalogue.sums[case.value].body for blank in d.words.lines[key].blanks.values() for case in blank.sum)
    return any(isinstance(ref, Ref) and ref.text in BY_SHARE for body in sums for ref in nodes(body))


def _hours(d: Desk, cost: tuple[Effect, ...]) -> int:
    """What giving it would leave owed, of the player's and everybody else's."""
    return sum(owed.whole for owed in _owed(d, cost))


def _owed(d: Desk, cost: tuple[Effect, ...]) -> Iterator[Claim]:
    """As the economy would write it down."""
    had = len(d.at.town.economy.claims)
    return (owed for effect in cost for owed in claimed(d.at.town, effect).claims[had:])
