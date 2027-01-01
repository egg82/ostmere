"""A small made-up catalogue and one save over it, moved once by a visit."""
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from fractions import Fraction

from ashfall_app.design.cards import ByCrew, Card, Outcome, Sets, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Join, Name, Not, Value
from ashfall_app.design.effects import Effect, On, StoreTarget
from ashfall_app.design.ids import BeatId, OutcomeId, PersonId, PlaceId, StateId, StretchId
from ashfall_app.design.records import Beat, Line, Move, OnStage, OnVisit, Question, Slot, StateDef, StateKind, Stretch
from ashfall_app.design.scenes.moves import Held, comes_to
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import Change, Step
from ashfall_app.economy.steps import begin as new_economy
from ashfall_app.engine.core.ids import CardId, LineKey, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.calendar import DAY, Asks, Calendar, dawn, next_dawn
from ashfall_app.game.known import NothingKnown, Seam
from ashfall_app.game.save import Save
from ashfall_app.game.versions import SAVE_FORMAT
from ashfall_app.game.visits import LookedIn, visit
from ashfall_app.story.state import Finish
from ashfall_app.story.steps import begin

ONE_ID, TWO_ID = StretchId("one"), StretchId("two")


TALK = (Slot.CHATTER, Slot.NAG, Slot.JOURNAL, Slot.SCREEN)


def seen(beat: str) -> Condition:
    return Atom(Fact.SEEN, beat)


def flag(state: str) -> Condition:
    return Atom(Fact.STATE, state)


def both(*parts: Condition) -> Condition:
    return Join(True, parts)


def sets(**values: Value) -> Sets:
    return {StateId(k): SetTo(v) for k, v in values.items()}


def beat(name: str, when: Condition = ALWAYS, stage: tuple[str, int] | None = None, light: bool = False, **more: object) -> Beat:
    lands = OnVisit(light) if stage is None else OnStage(CardId(stage[0]), stage[1])
    made = Beat(BeatId(name), ONE_ID, when, lands, "day", (PersonId("ann"), PersonId("bob")), PlaceId("p"), "", {})
    return replace(made, **more)


def line(name: str, where: Slot | str, seq: int = 1, when: Condition = ALWAYS, who: str = "telling", at: StretchId = ONE_ID,
         sets: Sets | None = None) -> Line:
    return Line(LineKey(name), at, where, Fraction(seq), who, when, name, {}, sets or {})


def card(name: str, stages: int | None = 1, needs: Mapping[int, Condition] | None = None,
         outcomes: tuple[Outcome, ...] = ()) -> Card:
    return Card(CardId(name), ONE_ID, PlaceId("p"), ALWAYS, ByCrew(None), stages, (), (), (), None, needs or {}, (), {}, (),
                outcomes, ALWAYS, ())


def outcome(name: str) -> Outcome:
    return Outcome(OutcomeId(name), ALWAYS, (Case(ALWAYS, Fraction(1)),), {})


def state(name: str, kind: StateKind = StateKind.FLAG, rule: Condition | None = None, fixed: Condition | None = None) -> StateDef:
    return StateDef(StateId(name), kind, (), 0 if kind is StateKind.COUNT else None,
                    None if rule is None else (Case(rule, True),), fixed)


def catalogue(beats: tuple[Beat, ...] = (), lines: tuple[Line, ...] = (), cards: tuple[Card, ...] = (),
              states: tuple[StateDef, ...] = (), second_opens: Condition = Atom(Fact.SEEN, "never"),
              questions: tuple[Question, ...] = ()) -> Catalogue:
    """Each beat with no line of its own is given one. A state that hushes is joined to the rest as the compile step does, and
    `hunt` is a job to be out on."""
    own = [line(f"{b.id}.1", b.id) for b in beats if b.says is None and not any(x.where == b.id for x in lines)]
    hushes = [(s.hushes, Not(Atom(Fact.STATE, s.id))) for s in states if s.hushes is not None]
    quiet = Join(True, tuple(bar for at, bar in hushes if at == TWO_ID))
    beats = tuple(replace(b, hush=quiet) if b.stretch == ONE_ID else b for b in beats)
    silence = Join(True, tuple(bar for _, bar in hushes))
    lines = tuple(replace(x, hush=silence) if x.where in TALK or x.where is Slot.RETURN and x.seq != 3 else x for x in lines)
    where: dict[Slot | str, tuple[Line, ...]] = {}
    for x in (*lines, *own):
        where[x.where] = (*where.get(x.where, ()), x)
    where = {at: tuple(sorted(xs, key=lambda x: (x.seq if at is Slot.RETURN else 0, x.stretch == ONE_ID, x.seq))) if isinstance(at, Slot) else xs
             for at, xs in where.items()}
    stretches = (Stretch(ONE_ID, 0, 1, ALWAYS, seen("never")), Stretch(TWO_ID, 1, 1, second_opens, seen("never")))
    return Catalogue("", stretches, {s.id: s for s in states}, {b.id: b for b in beats}, {q.id: q for q in questions}, {c.id: c for c in (card("hunt", None), *cards)}, (), {}, {}, (),
                     where, frozenset(), frozenset(), {}, ())


@dataclass
class World(NothingKnown):
    """An economy as a scenario has it."""

    stages: dict[str, int] = field(default_factory=dict[str, int])
    out: dict[str, str] = field(default_factory=dict[str, str])
    stores: dict[str, Held] = field(default_factory=dict[str, Held])
    values: dict[Name, Value | frozenset[str]] = field(default_factory=dict[Name, "Value | frozenset[str]"])
    applied: list[Change] = field(default_factory=list[Change])

    def value(self, name: Name) -> Value | frozenset[str]:
        if name[0] is Fact.STAGE:
            return self.stages.get(name[1], 0)
        return self.values[name] if name in self.values else super().value(name)

    def busy(self, person: PersonId) -> CardId | None:
        job = self.out.get(person)
        return None if job is None else CardId(job)

    def store(self, store: StoreId, facts: object = None) -> Held:
        return self.stores.get(store, Held(0, None))

    def due(self, cost: tuple[Effect, ...], facts: object = None) -> Mapping[StoreId, int]:
        total = Counter[StoreId]()
        for each in cost:
            assert isinstance(each.amount, Fraction)
            if each.on is On.STORE:
                total.update({t.store: int(each.amount * ONE) for t in each.reaches if isinstance(t, StoreTarget)})
        return total

    def seam(self) -> Seam:
        def apply(economy: Economy, catalogue: Catalogue, facts: object, changes: tuple[Change, ...]) -> Step:
            self.applied += changes
            for store, due in (d for c in changes if isinstance(c, Effect) for d in self.due((c,)).items()):
                now = self.store(store)
                self.stores[store] = Held(max(0, now.stock - due), now.room)
            for move in (c for c in changes if isinstance(c, Move)):
                now = self.store(move.store)
                self.stores[move.store] = Held(now.stock + comes_to(move, now), now.room)
            return Step(economy, None, frozenset())

        def still(economy: Economy, *_: object) -> Step:
            return Step(economy, None, frozenset())
        return Seam(lambda economy, catalogue: self, apply, still)


def new(book: Catalogue) -> Save:
    return Save(SAVE_FORMAT, 1, "", 0, Calendar(DAY), new_economy(book, DAY), begin(book))


def look(save: Save, book: Catalogue, days: int = 0, world: World | None = None, read: bool = True) -> LookedIn:
    """A visit a minute later, or after that many dawns. Whatever it left to read is read, unless `read` is False."""
    calendar = save.calendar
    for _ in range(days):
        calendar = dawn(calendar).calendar
    now = calendar.last_seen + 60 if not days else next_dawn(calendar) - DAY + 60
    got = visit(replace(save, calendar=calendar), book, now, Asks.OPENS, (world or World()).seam())
    return replace(got, save=replace(got.save, story=replace(got.save.story, unshown=()))) if read else got


def sit(save: Save, book: Catalogue, world: World) -> LookedIn:
    """The page, still open, asks again a minute later."""
    return visit(save, book, save.calendar.last_seen + 60, Asks.READS, world.seam())


def owe(save: Save, name: str, stage: int = 1, ended: str | None = None, at: int = 10**9) -> Save:
    finish = Finish(CardId(name), stage, None if ended is None else OutcomeId(ended), at)
    return replace(save, story=replace(save.story, owed=(*save.story.owed, finish)))


def with_states(save: Save, **values: Value) -> Save:
    return replace(save, story=replace(save.story, states={**save.story.states, **{StateId(k): v for k, v in values.items()}}))


def names(got: LookedIn) -> list[str]:
    return [scene.beat for scene in got.scenes]


def held(stock: int, room: int | None = None) -> Held:
    return Held(stock * ONE, None if room is None else room * ONE)
