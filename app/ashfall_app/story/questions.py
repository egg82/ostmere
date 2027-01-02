"""Questions: when one is on screen, what can be picked, what an answer does, and when going past one leaves it (EN27 to EN34). What a
later stretch `closes` is joined to `when`, `again` and `until` by the compile step."""
from collections.abc import Iterable
from dataclasses import dataclass, replace

from ..design.cards import SetTo
from ..design.conditions import Cases, Fact, Name
from ..design.effects import Effect
from ..design.ids import StateId
from ..design.records import Answer, Move, Question
from ..design.parts.worked_out import left_at
from ..design.saying.versions import versions
from ..engine.core.ids import AnswerId, LineKey, OfferId
from .reading import Working
from .results import said
from .state import Answered, Asked, Reply, Said, Since, Story

DAY = 1
"""The dawns between a question's card being seen and the visit it can still be answered on, the last before it is left (EN28)."""


@dataclass(frozen=True)
class Choice:
    answer: Answer
    can: bool
    """Whether it can be picked, but for what the player has: the story doesn't read the stores."""
    grey: LineKey | None
    """Why it can't be."""
    cost: tuple[Effect, ...]
    stands: bool
    """How things are now. It is on the page even where it can't be picked, and changing to it is no change."""


@dataclass(frozen=True)
class Shown:
    """A question the page has: one that is asked, or an answer that can still be changed."""

    question: Question
    asked: Asked | None
    """None: it is answered and can be changed."""
    choices: tuple[Choice, ...]


@dataclass(frozen=True)
class Settled:
    lines: tuple[Said, ...] = ()
    asks: tuple[Effect | Move, ...] = ()


def asked(work: Working) -> None:
    """Questions that have opened go on screen, once the visit's scenes and talk are done."""
    for question in work.catalogue.questions.values():
        again = _asks_again(work, question)
        if question.id in work.story.asked or not (again or _asks_first(work, question)):
            continue
        since = work.story.since if question.id in work.story.since else {**work.story.since, question.id: work.now}
        on_screen = {**work.story.asked, question.id: Asked(work.now, again)}
        work.change(replace(work.story, asked=on_screen, since=since), ((Fact.OPEN, question.id), (Fact.DAYS, question.id)))


def _asks_first(work: Working, question: Question) -> bool:
    return work.facts.holds(question.when) and work.stands(question, again=False)


def _asks_again(work: Working, question: Question) -> bool:
    """Once, however its second asking ends."""
    was = work.story.answered.get(question.id)
    return (question.again is not None and was is not None and not was.asked_again and work.facts.holds(question.again)
            and work.stands(question, again=True))


def held_back(story: Story, question: OfferId) -> bool:
    """A question the player hasn't seen isn't on the page before the scenes it came with have been read to the end (SC7)."""
    return bool(story.unshown) and question in story.asked and story.asked[question].seen is None


def seen(story: Story, questions: Iterable[OfferId], now: Since) -> Story:
    """Their cards are on screen. The first time counts."""
    fresh = {q: replace(story.asked[q], seen=now) for q in questions
             if q in story.asked and story.asked[q].seen is None and not held_back(story, q)}
    return replace(story, asked={**story.asked, **fresh}) if fresh else story


def passed_over(work: Working, just_back: bool) -> Settled:
    """Questions the player has gone past again are left (EN28). After coming home, before any scene."""
    lines, asks = list[Said](), list[Effect | Move]()
    for question in work.catalogue.questions.values():
        on_screen = work.story.asked.get(question.id)
        if question.left is None or on_screen is None or on_screen.seen is None or just_back and not question.left.soon:
            continue
        if not (question.left.soon or on_screen.last_visit):
            if work.now.dawn - on_screen.seen.dawn >= DAY:
                asked = {**work.story.asked, question.id: replace(on_screen, last_visit=True)}
                work.change(replace(work.story, asked=asked))
            continue
        done = _leave(work, question, on_screen)
        lines += done.lines
        asks += done.asks
    return Settled(tuple(lines), tuple(asks))


def _leave(work: Working, question: Question, on_screen: Asked) -> Settled:
    was, left = work.story.answered.get(question.id), question.left
    assert left is not None
    if on_screen.again:
        assert was is not None
        work.change(_answered(work.story, question.id, replace(was, asked_again=True)), ((Fact.OPEN, question.id),))
        return Settled()
    cost = _first(work, left.cost)
    work.put(left.sets, _answered(work.story, question.id, Answered(None, Reply.LEFT, work.now)), ((Fact.OPEN, question.id),))
    return Settled(_reply(work, f"{question.id}=left"), (*cost, *_given(work, left.gives)))


def answer(work: Working, question: Question, choice: AnswerId) -> Settled:
    """Its cost is read before it sets anything, as the page showed it, and what it gives after, as a scene's is."""
    on_screen = work.story.asked.get(question.id)
    picked = next(c for c in choices(work, question) if c.answer.id == choice and c.can)
    was, reply = work.story.answered.get(question.id), Reply.NO if picked.answer.refuses else Reply.YES
    if on_screen is not None:
        now = Answered(choice, reply, work.now, asked_again=on_screen.again)
    else:
        now = Answered(choice, reply, work.now if was is None else was.at, True, was is not None and was.asked_again)
    work.put(picked.answer.sets, _answered(work.story, question.id, now), ((Fact.OPEN, question.id),))
    lines = _reply(work, f"{question.id}={choice}") if on_screen is not None else _reply(work, f"{question.id}>{choice}", once=True)
    charged = () if picked.answer.claimed_by else picked.cost   # a rate takes it
    return Settled(lines, (*charged, *_given(work, picked.answer.gives)))


def _answered(story: Story, question: OfferId, now: Answered) -> Story:
    return replace(story, asked={k: v for k, v in story.asked.items() if k != question}, answered={**story.answered, question: now})


def _reply(work: Working, where: str, once: bool = False) -> tuple[Said, ...]:
    """What somebody says to it. A change is remarked on once a game."""
    lines = tuple(x for x in versions(work.catalogue, where, work.facts) if not once or x.id not in work.story.said)
    if once and lines:
        work.change(replace(work.story, said=work.story.said | {x.id for x in lines}))
    spoken = tuple(said(work, line) for line in lines if line.text)
    for line in lines:
        work.put(line.sets)
    return spoken


def _given(work: Working, moves: tuple[Move, ...]) -> tuple[Move, ...]:
    return tuple(move for move in moves if work.facts.holds(move.when))


def _first[T](work: Working, cases: Cases[tuple[T, ...]]) -> tuple[T, ...]:
    return next((case.value for case in cases if work.facts.holds(case.when)), ())


def can_change(work: Working, question: Question) -> bool:
    return bool(question.changes) and question.id not in work.story.asked and work.settled(question) and work.facts.holds(question.until)


def changeable(work: Working, question: Question) -> bool:
    """It can be changed, and to something that can be picked now: until then it has no row (SC85)."""
    return can_change(work, question) and any(c.can for c in choices(work, question))


def given(work: Working, question: Question) -> Answer | None:
    """The answer that stands, of a question that has been given one and isn't asked again now."""
    was = work.story.answered.get(question.id)
    if was is None or was.answer is None or question.id in work.story.asked:
        return None
    # after a change the question's own state still says the first answer
    sets = (question.changes, question.answers) if was.changed or can_change(work, question) else (question.answers, question.changes)
    now = next((a for each in sets if (a := _standing(work, question, each))), None)
    return now or next((a for each in sets for a in each if a.id == was.answer), None)


def shown(work: Working) -> tuple[Shown, ...]:
    """Every question on screen and every answer that can be changed, as the catalogue has them."""
    return tuple(Shown(q, work.story.asked.get(q.id), choices(work, q)) for q in work.catalogue.questions.values()
                 if q.id in work.story.asked and not held_back(work.story, q.id) or changeable(work, q))


def choices(work: Working, question: Question) -> tuple[Choice, ...]:
    """The answers on screen, one to an id: those that can be picked, those greyed with their line, and the one that stands. Any other
    isn't there at all (EN32), nor is a change to what already is so. None if the question is neither asked nor changeable, or is
    held back."""
    if held_back(work.story, question.id):
        return ()
    changing = question.id not in work.story.asked
    if changing:
        answers = question.changes if can_change(work, question) else ()
    else:
        answers = question.answers
    standing = _standing(work, question, answers)
    if changing and standing is None and answers:   # no change goes back to a first answer that stands, and it is on screen all the same
        standing = _standing(work, question, question.answers)
        answers = (*answers, standing) if standing else answers
    found = dict[AnswerId, Choice]()
    for each in answers:
        stands, holds = each is standing, work.facts.holds(each.when)
        can = holds and not (changing and _is_so(work, question, each))
        grey = None if holds else next((case.value for case in each.greys if work.facts.holds(case.when)), None)
        if (can or grey is not None or stands) and (each.id not in found or can and not found[each.id].can):
            found[each.id] = Choice(each, can, grey, _first(work, each.cost), stands)
    return tuple(found.values())


def _standing(work: Working, question: Question, answers: tuple[Answer, ...]) -> Answer | None:
    """The one whose settings are how things are: a scene can have changed them since. Of several, the last one given, then one that
    can't be picked again. None before the first answer."""
    if not work.settled(question):
        return None
    last = work.story.answered.get(question.id)
    match = [a for a in answers if _is_so(work, question, a)]
    if not match:   # a change can also set that there was one, which isn't so before the first
        so = {a.id for a in question.answers if _is_so(work, question, a)}
        match = [a for a in answers if a.id in so]
    match.sort(key=lambda a: (last is None or a.id != last.answer, work.facts.holds(a.when)))
    return match[0] if match else None


def _is_so(work: Working, question: Question, each: Answer) -> bool:
    """Every plain value it sets is so now. An amount added isn't compared, and with nothing to compare it is so if it was given. Asked
    again, the question's own state is still the first answer, and of one that was left it says only that, so neither says anything of now."""
    last = work.story.answered.get(question.id)
    silent = question.id in work.story.asked or last is not None and last.answer is None
    told: dict[Name, object] = {left_at(StateId(name)): to.value for name, to in each.sets.items()
                                if isinstance(to, SetTo) and not (name == question.id and silent)}
    if not told:
        return last is not None and last.answer == each.id
    return all(work.facts.value(name) == value for name, value in told.items())
