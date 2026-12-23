"""Made-up questions for the scenarios, and the few things done to one."""
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import Sets
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Op, Value
from ashfall_app.design.effects import Do, Effect, On, Per, StoreTarget
from ashfall_app.design.ids import EffectId, PlaceId, StateId
from ashfall_app.design.records import Answer, Left, Move, Question
from ashfall_app.engine.core.ids import AnswerId, LineKey, OfferId, StoreId
from ashfall_app.game.calendar import since
from ashfall_app.game.known import Rest
from ashfall_app.game.save import Save
from ashfall_app.game.visits import LookedIn
from ashfall_app.story import questions, steps
from ashfall_app.story.reading import Working
from ashfall_app.story.steps import Told
from tests.story.small import ONE_ID, World, look, sets


def costs(store: str, amount: int, name: str = "") -> tuple[Effect, ...]:
    target = StoreTarget(StoreId(store))
    return (Effect(EffectId(name or f"{store}{amount}"), On.STORE, store, Do.TAKE, Fraction(amount), Per.ONCE, None, (target,)),)


def reply(name: str, when: Condition = ALWAYS, does: Sets | None = None, cost: tuple[Case[tuple[Effect, ...]], ...] = (),
          grey: tuple[Case[LineKey], ...] = (), gives: tuple[Move, ...] = (), refuses: bool = False) -> Answer:
    return Answer(AnswerId(name), (), when, grey, cost, gives, does or {}, refuses)


def left(soon: bool = False, does: Sets | None = None, cost: tuple[Case[tuple[Effect, ...]], ...] = ()) -> Left:
    return Left(does or {}, soon, cost, ())


def question(name: str, when: Condition = ALWAYS, answers: tuple[Answer, ...] | None = None, gone_past: Left | None = None,
             changes: tuple[Answer, ...] = (), until: Condition = ALWAYS, again: Condition | None = None) -> Question:
    """Its answers and `left` set its own state, as the sheets' do."""
    own = tuple(replace(a, sets={**a.sets, **sets(**{name: str(a.id)})}) for a in answers or (reply("yes"), reply("no", refuses=True)))
    if gone_past is not None:
        gone_past = replace(gone_past, sets={**gone_past.sets, **sets(**{name: "left"})})
    return Question(OfferId(name), ONE_ID, when, (), PlaceId("p"), LineKey(f"{name}.told"), own, gone_past, None, changes, until, again)


def is_(state: str, value: str) -> Condition:
    return Atom(Fact.STATE, state, Op.IS, value)


def is_open(name: str) -> Condition:
    return Atom(Fact.OPEN, name)


def on_screen(save: Save) -> list[str]:
    return list(save.story.asked)


def state_of(save: Save, name: str) -> Value:
    return save.story.states.get(StateId(name))


def see(save: Save) -> Save:
    """The page has shown every question it has."""
    return replace(save, story=steps.cards_seen(save.story, save.story.asked, since(save.calendar)))


def gone_past(save: Save, book: Catalogue, days: int = 1, world: World | None = None) -> LookedIn:
    """The last visit it can be answered on, a day after its card was seen, and the one that leaves it, after `days`."""
    return look(look(save, book, 1, world).save, book, days, world)


def reading(save: Save, book: Catalogue, world: World | None = None) -> Working:
    return Working(save.story, book, Rest(save.calendar, world or World()), since(save.calendar))


def give(save: Save, book: Catalogue, name: str, choice: str, world: World | None = None) -> tuple[Save, Told]:
    told = steps.answer(save.story, book, reading(save, book, world).facts, OfferId(name), AnswerId(choice), since(save.calendar))
    return replace(save, story=told.story), told


def picks(save: Save, book: Catalogue, name: str, which: Callable[[questions.Choice], bool] = lambda c: c.can) -> list[str]:
    return [c.answer.id for c in questions.choices(reading(save, book), book.questions[OfferId(name)]) if which(c)]
