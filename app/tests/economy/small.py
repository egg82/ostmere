"""Made-up catalogues, a few records each, for the economy's scenarios."""
from collections.abc import Callable, Mapping
from fractions import Fraction
from typing import Any

from ashfall_app.design.cards import ByCrew, Card, SetTo, Standing
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Condition, Fact, Name, Value
from ashfall_app.design.effects import Do, Effect, On, Per, StoreTarget, Target
from ashfall_app.design.ids import CrewId, EffectId, PersonId, PlaceId, StateId, StretchId
from ashfall_app.design.records import Answer, Question, StateDef, StateKind, Stretch
from ashfall_app.economy.cards import set_now, state_of
from ashfall_app.economy.live import LiveFacts
from ashfall_app.economy.loop import NOW, Asks, Loop
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.state import Economy, Trip
from ashfall_app.economy.limits.floors import backings_now
from ashfall_app.economy.stores import Backing, Town
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE, units
from tests.economy.towns import facts_of

HOUR = 3600
HAND_HOUR = units(1)
"""An hour of one pair of hands, as a card counts its work."""
DAY = 24 * HOUR
type Number = int | str | Fraction


def rate(name: str, on: On, store: str, amount: Number, per: Per = Per.HOUR, op: Do = Do.ADD, when: Condition = ALWAYS,
         within: tuple[Target, ...] = (), unit: str | None = None) -> Effect:
    return Effect(EffectId(name), on, store, op, Fraction(amount), per, None, (StoreTarget(StoreId(store)),), within, when, unit=unit)


def card(name: str, inputs: Mapping[str, int] | None = None, standing: Standing | None = None) -> Card:
    needs = {StoreId(s): Fraction(n) for s, n in (inputs or {}).items()}
    return Card(CardId(name), StretchId("one"), PlaceId("town"), ALWAYS, ByCrew(None), None if standing else 1,
                (Case(ALWAYS, needs),), (), (), None, {}, (), {}, (), (), ALWAYS, (), standing)


def line(name: str, makes: Mapping[str, Number], takes: Mapping[str, Number] | None = None) -> Card:
    """A line in the mix: what a hand-hour makes, and what each of the first thing takes."""
    made, taken = ([(StoreId(s), Fraction(n)) for s, n in of.items()] for of in (makes, takes or {}))
    return card(name, standing=Standing(tuple(made), tuple(taken), None, None, None))


def question(name: str, stretch: str = "one") -> Question:
    answers = [Answer(AnswerId(a), (), ALWAYS, (), (), (), {}, refuses=a == "no") for a in ("yes", "no")]
    return Question(OfferId(name), StretchId(stretch), ALWAYS, (), PlaceId("town"), LineKey("told"), tuple(answers), None, None, (),
                    ALWAYS, None)


def small(*effects: Effect, cards: tuple[Card, ...] = (), counts: tuple[str, ...] = (), questions: tuple[Question, ...] = (),
          stores: tuple[str, ...] = (), mouths: int = 0) -> Catalogue:
    """`counts` are states the game counts, and `mouths` people who are always in town."""
    states = {StateId(s): StateDef(StateId(s), StateKind.FLAG, (), None, None, measured=True) for s in counts}
    stretches = tuple(Stretch(StretchId(name), act, act, ALWAYS, ALWAYS) for act, name in enumerate(("one", "two"), 1))
    return Catalogue("small", stretches, states, {}, {q.id: q for q in questions}, {c.id: c for c in cards}, (),
                     {PersonId(f"m{n}"): (Case(ALWAYS, True),) for n in range(mouths)},
                     {e.id: e for e in effects}, (), {}, frozenset(), frozenset(StoreId(s) for s in stores), {}, ())


OPEN: dict[Name, Value] = {(Fact.OPENED, "one"): True}


class Played(Loop):
    """A town that is told `given`, and in which what the economy sets is set."""

    def __init__(self, economy: Economy, made: Catalogue, given: Mapping[Name, Value], asks: Asks = NOW) -> None:
        super().__init__(economy, made, facts_of(made, given), asks)
        self.given = given

    def put(self) -> None:
        fell = dict[Name, Value]()
        for s, to in ((s, to) for sets in self.sets for s, to in sets.items()):
            was = self.given.get((Fact.STATE, s), 0)
            fell[Fact.STATE, s] = to.value if isinstance(to, SetTo) else int(str(was)) + to.by
        self.given = {**self.given, **fell}
        self.live = LiveFacts(self.plan, facts_of(self.plan.catalogue, self.given))


def begun(economy: Economy, made: Catalogue, facts: Mapping[Name, Value] = OPEN, hands: Mapping[str, Number] | None = None,
          backings: Callable[[Town], tuple[Backing, ...]] = backings_now, out: int | None = None, **more: Any) -> Played:
    """`out` is the hours every party is gone for a stage, and those picked go as soon as the card lets them. `more` is the other seams."""
    working = pinned(hands or {})
    return Played(economy, made, facts, Asks(lambda _: working, backings, leaves,
                                             lambda _town, _card, _trip: None if out is None else out * HOUR, **more))


def none_left(crew: CrewId, who: PersonId) -> bool:
    """Everybody whom a crew names is on it."""
    return False


def pinned(hands: Mapping[str, Number]) -> tuple[Worker, ...]:
    """So many hands on each card, who do nothing else."""
    return tuple(Worker(((PersonId(f"on_{c}"), Fraction(n)),), ({CardId(c): Fraction(1)},)) for c, n in hands.items())


def leaves(town: Town, job: Card) -> Trip | None:
    people, now = state_of(town.economy, job.id).next_party, town.economy.time
    return Trip(people, (), now, now, set_now(job, town.facts)) if people else None


def went(loop: Played, hours: Number) -> Played:
    """The same town, so many hours on, through every stage that finishes."""
    through(loop, loop.economy.time + int(Fraction(hours) * HOUR))
    loop.now()
    return loop


def through(loop: Played, to: int) -> Played:
    """Up to `to`, past every stage that finishes and with every setting that falls. No mark is applied."""
    while loop.run(to) is not None or loop.sets:
        loop.put()
    return loop


def there(economy: Economy, store: str) -> Fraction:
    return Fraction(economy.stores[StoreId(store)].start_value, QUANTITY_SCALE)


def counted(loop: Loop, name: str) -> Value:
    """What the game counts for a state now."""
    loop.now()
    return loop.live.counts[StateId(name)]
