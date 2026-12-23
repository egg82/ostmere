"""A story, and the rest of a save, made out of what the solver found."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import BeatId, PersonId, StateId, StretchId
from ashfall_app.design.records import Question
from ashfall_app.engine.core.ids import AnswerId, CardId, OfferId
from ashfall_app.story.reading import Working
from ashfall_app.story.state import Answered, Asked, Reply, Since, Story
from ashfall_app.story.steps import begin
from tests.story.whens.solver import Domain, Solver, Wanted

NOW = 1_000
WAYS = 40
"""How many of the solver's ways are tried in the game before it counts as not found."""


@dataclass(frozen=True)
class Elsewhere:
    """What the calendar and the economy answer."""

    known: Mapping[Name, Value | frozenset[str]]

    def value(self, name: Name) -> Value | frozenset[str]:
        return self.known.get(name, {Fact.STAGE: 0, Fact.DONE: False, Fact.PARTY: 0, Fact.SENT: frozenset[str]()}.get(name[0]))

    def busy(self, person: PersonId) -> CardId | None:
        return None


@dataclass(frozen=True)
class Made:
    story: Story
    rest: Elsewhere
    book: Catalogue

    def on(self, day: int, story: Story | None = None) -> Working:
        """`day` dawns later, somebody having looked in on each."""
        return Working(story or self.story, self.book, self.rest, Since(NOW + day, NOW + day))


def _least(values: Domain) -> Value:
    return min(values, key=lambda v: (v is not None, v is not False, str(type(v)), v if isinstance(v, int) else 0, str(v)))


def _picked(made: Catalogue, name: Name, values: Domain) -> Value:
    """How the fact is before anything has happened, if it may be."""
    state = made.states.get(StateId(name[1])) if name[0] is Fact.STATE else None
    return state.start if state is not None and state.start in values else _least(values)


def _happened(facts: Mapping[Name, Value]) -> dict[str, Since] | None:
    """Nothing can have been looked in on more days than have passed."""
    out = dict[str, Since]()
    for name in {n for fact, n in facts if fact in (Fact.SEEN, Fact.DAYS, Fact.VISITED)}:
        days, visited = facts.get((Fact.DAYS, name)), facts.get((Fact.VISITED, name))
        if days is None and visited is None and not facts.get((Fact.SEEN, name)):
            continue
        looked = int(visited or 0)
        gone = int(days) if days is not None else looked
        if looked > gone:
            return None
        out[name] = Since(NOW - gone, NOW - looked)
    return out


def _cards(made: Catalogue, facts: Mapping[Name, Value]) -> dict[Name, Value | frozenset[str]] | None:
    out = dict[Name, Value | frozenset[str]]()
    for card in {n.partition("=")[0] for fact, n in facts if fact in (Fact.STAGE, Fact.DONE, Fact.PARTY, Fact.SENT)}:
        named = [n.partition("=")[2] for (fact, n), v in facts.items() if fact is Fact.SENT and v and n.partition("=")[0] == card]
        size = int(facts.get((Fact.PARTY, card)) or 0)
        if len(named) > size:
            return None
        stages, at = made.cards[CardId(card)].stages, int(facts.get((Fact.STAGE, card)) or 0)
        out[(Fact.SENT, card)] = frozenset((*named, *(f"nobody{n}" for n in range(size - len(named)))))
        out |= {(Fact.PARTY, card): size, (Fact.STAGE, card): at,
                (Fact.DONE, card): bool(facts.get((Fact.DONE, card))) if stages is None else at >= stages}
    return out


def made_of(made: Catalogue, question: Question, held: Mapping[Name, Domain]) -> Made | None:
    facts = {name: _picked(made, name, values) for name, values in held.items()}
    happened, cards = _happened(facts), _cards(made, facts)
    if happened is None or cards is None:
        return None
    states = {StateId(n): v for (fact, n), v in facts.items() if fact is Fact.STATE}
    told = {n: v for n, v in states.items() if n in made.states and not made.states[n].measured}
    opened = [OfferId(n) for (fact, n), v in facts.items() if fact is Fact.OPEN and v]
    since = Since(NOW - 1, NOW - 1)
    own = told.get(StateId(question.id))
    given = {} if own is None else {question.id: Answered(None, Reply.LEFT, since) if own == "left" else Answered(AnswerId(str(own)), Reply.YES, since)}
    story = replace(
        begin(replace(made, questions={}, stretches=(), states={})), states=told, answered=given,
        seen={BeatId(n): at for n, at in happened.items() if n in made.beats},
        since={"start": Since(0, 0), **{n: at for n, at in happened.items() if n not in made.beats}},
        asked={q: Asked(since) for q in opened}, opened=frozenset(StretchId(n) for (fact, n), v in facts.items() if fact is Fact.OPENED and v))
    others: dict[Name, Value | frozenset[str]] = {(Fact.STATE, n): v for n, v in states.items() if n not in told}
    book = replace(made, questions={q: made.questions[q] for q in (question.id, *opened)})
    return Made(story, Elsewhere({**others, **cards}), book)


def found(solver: Solver, question: Question, *goals: Wanted) -> Iterator[Made]:
    """Saves in which the goals should hold, for the game to read."""
    for n, held in enumerate(solver.saves(goals)):
        if n == WAYS:
            return
        save = made_of(solver.made, question, held)
        if save is not None:
            yield save
