"""Questions for the blind scenarios: one asked by `ann`, with a yes, a no and what happens if it's left."""
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from fractions import Fraction

from ashfall_app.design.cards import Sets
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Cases, Condition, Value
from ashfall_app.design.effects import Do, Effect, On, Per, StoreTarget
from ashfall_app.design.ids import EffectId, PersonId, PlaceId
from ashfall_app.design.records import Answer, Left, Line, Move, Question, StateDef, StateKind
from ashfall_app.engine.core.ids import AnswerId, LineKey, OfferId, StoreId
from ashfall_app.game.actions import GiveAnswer, Refusal
from ashfall_app.game.answers import give
from ashfall_app.game.api import look as looks
from ashfall_app.game.calendar import since
from ashfall_app.game.page import Look
from ashfall_app.game.save import Save
from ashfall_app.game.visits import LookedIn, facts_of
from ashfall_app.story import questions, steps
from ashfall_app.story.reading import Working
from ashfall_app.story.state import Reply

from tests.story import small
from tests.story.small import ONE_ID, catalogue, held, new, sets, state

ASK, OTHER = OfferId("o_ask"), OfferId("o_other")
FREE: Cases[tuple[Effect, ...]] = (Case(ALWAYS, ()),)


def takes(store: str, amount: int, on: On = On.STORE) -> tuple[Effect, ...]:
    target = StoreTarget(StoreId(store))
    return (Effect(EffectId(f"cost:{store}:{amount}"), on, store, Do.TAKE, Fraction(amount), Per.ONCE, None, (target,)),)


def answer(name: str, cost: Cases[tuple[Effect, ...]] = FREE, more: Sets | None = None, when: Condition = ALWAYS,
           greys: Cases[LineKey] = (), gives: tuple[Move, ...] = (), refuses: bool | None = None) -> Answer:
    return Answer(AnswerId(name), (LineKey(f"{name}.label"),), when, greys, cost, gives, {**sets(chose=name), **(more or {})},
                  name == "no" if refuses is None else refuses)


def left(soon: bool = False) -> Left:
    return Left(sets(went=True), soon, FREE, ())


def ask(name: OfferId = ASK, when: Condition = ALWAYS, answers: tuple[Answer, ...] | None = None, left: Left | None = None,
        changes: tuple[Answer, ...] = (), until: Condition = ALWAYS, again: Condition | None = None) -> Question:
    return Question(name, ONE_ID, when, (PersonId("ann"),), PlaceId("p"), LineKey("told"), answers or (answer("yes"), answer("no")),
                    left, None, changes, until, again)


def book_of(*asked: Question, states: tuple[StateDef, ...] = (), lines: tuple[Line, ...] = ()) -> Catalogue:
    named = {s.id for s in states}
    own = (state("chose", StateKind.CHOICE), state("tally", StateKind.COUNT), *(state(x) for x in ("went", "on", "again", "second", "bar", "sent", "dear")))
    return catalogue(questions=asked, states=(*states, *(s for s in own if s.id not in named)), lines=lines)


@dataclass
class World:
    """The stores behind a scenario, for as many moves as it makes."""

    rest: small.World = field(default_factory=small.World)

    @classmethod
    def holding(cls, **stores: int) -> "World":
        return cls(small.World(stores={k: held(v) for k, v in stores.items()}))

    def stock(self, store: str) -> int:
        return self.rest.store(StoreId(store)).stock // held(1).stock

    def look(self, save: Save, book: Catalogue, days: int) -> LookedIn:
        return small.look(save, book, days, self.rest)

    def sit(self, save: Save, book: Catalogue) -> Save:
        return small.sit(save, book, self.rest).save

    def tries(self, save: Save, book: Catalogue, choice: str) -> "Save | Refusal":
        got = give(save, book, GiveAnswer(ASK, AnswerId(choice)), self.rest.seam())
        return got if isinstance(got, Refusal) else got.save

    def given(self, save: Save, book: Catalogue, choice: str) -> Save:
        got = self.tries(save, book, choice)
        assert not isinstance(got, Refusal), got
        return got

    def choices(self, save: Save, book: Catalogue) -> Mapping[str, questions.Choice]:
        """What the page has for the question, by answer, and nothing if it has no such question."""
        work = Working(save.story, book, facts_of(save, book, self.rest.seam()), since(save.calendar))
        return {c.answer.id: c for shown in questions.shown(work) if shown.question.id == ASK for c in shown.choices}


def visits(book: Catalogue, *days: int, save: Save | None = None) -> Save:
    """Looked in after each of these many dawns, with nothing opened."""
    save = save or new(book)
    for n in days:
        save = World().look(save, book, n).save
    return save


def opened(save: Save) -> Save:
    """The player opens the question's page."""
    return looks(save, catalogue(), save.economy.time, Look(questions=frozenset({ASK})), frozenset())


def put(save: Save, book: Catalogue, **values: Value) -> Save:
    told = steps.put(save.story, book, facts_of(save, book, small.World().seam()), sets(**values), since(save.calendar))
    return replace(save, story=told.story)


def on_screen(save: Save) -> set[str]:
    return set(save.story.asked)


def reply_of(save: Save) -> Reply | None:
    last = save.story.answered.get(ASK)
    return None if last is None else last.reply


def state_of(save: Save, name: str) -> Value:
    return next((v for k, v in save.story.states.items() if k == name), None)
