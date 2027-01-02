"""What the first held working gives, along the order the player set (EN58, EN113, EN114, EN122). Every need comes from the one table
of the rates that say a need in measures (EN59)."""
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.conditions import Atom, Cases, Condition, Fact, Name, Value
from ...design.effects import CardTarget, Do, Effect, On, StateTarget
from ...design.evaluate import first, holds
from ...design.facts import KeptFacts
from ...design.ids import StateId
from ...design.until_change.same import Same
from ...design.parts.worked_out import FEEDS, OF_THE_ORDER
from ...engine.core.ids import CardId
from ..plan import Plan
from ..settling.counts import number

MEASURES = "measures"
WORKING = CardTarget(CardId("anchor"), None)
STANDS, SECOND = Atom(Fact.SEEN, "working_stands"), Atom(Fact.DONE, "anchor_2")
ORDER_IS = StateId("chain_is")
NONE = Fraction(0)


class Gets(Enum):
    WHOLE = "whole"
    LESSER = "lesser"
    COLD = "cold"


@dataclass(frozen=True)
class Need:
    whole: Fraction
    lesser: Fraction


@dataclass(frozen=True)
class Place:
    thing: str
    low: bool = False
    """The player has it take its lesser need."""


@dataclass(frozen=True)
class Fed:
    thing: str
    gets: Gets
    takes: Fraction


@dataclass(frozen=True)
class Chain:
    """`moves` is what the working gives a day, and `left` what nothing on the list took."""

    moves: Fraction
    fed: tuple[Fed, ...]

    @property
    def left(self) -> Fraction:
        return self.moves - sum((f.takes for f in self.fed), NONE)


def _low(*things: str) -> tuple[Place, ...]:
    return tuple(Place(t, True) for t in things)


_POST, _FORGE, _WALL = Place("post"), Place("forge"), Place("wall")
BASES: Mapping[str, tuple[Place, ...]] = {
    **{one: (Place(one),) for one in ("forge", "gallery", "beds", "post", "wall")},
    **{f"{a}_{b}": (Place(a), Place(b)) for one, two in (("forge", "wall"), ("gallery", "yard"), ("beds", "greens")) for a, b in ((one, two), (two, one))},
    **{f"{a}_{b}_low": _low(a, b) for a, b in (("forge", "wall"), ("gallery", "yard"), ("beds", "greens"))},
    "post_forge": (_POST, *_low("forge"), _WALL), "forge_post": (_FORGE, _POST, _WALL), "forge_post_low": (*_low("forge", "post"), _WALL),
    "nothing": (),
}
"""By what `chain_is` says."""
THIRD: Mapping[str, str] = {"ember": "floor", "lamp": "reading", "quick": "small"}
"""By the player's pick."""
SETTINGS = tuple(StateId(name) for name in ("chain_way", "post_order", "third_at", "fourth_at", "fifth_at", "sixth_at"))
"""Where the player puts each thing. These alone wait for the next light."""
FED: Mapping[StateId, tuple[str, ...]] = {StateId(name): things for name, things in {
    **{f"fed_{thing}": (thing,) for thing in ("forge", "wall", "gallery", "yard", "beds", "greens", "post", *THIRD.values(), "sick")},
    "fed_trade": ("pans", "hides", "camp_lamps", "gate_lamps", "bed"), "fed_last": ("hearth", "stones", "road_lamps", "barley")}.items()}
"""The state that says what each thing gets."""


def shared(moves: Fraction, order: tuple[Place, ...], needs: Mapping[str, Need], second: bool = False) -> Chain:
    """Each takes its whole need, else its lesser one, else nothing, and what is left runs on. `second`: the second working is set, and
    everything has its whole need."""
    left, out = moves, list[Fed]()
    for place in order:
        need = needs[place.thing]
        if second:
            out.append(Fed(place.thing, Gets.WHOLE, NONE))
            continue
        gets, takes = (Gets.WHOLE, need.whole) if not place.low and left >= need.whole else (
            (Gets.LESSER, need.lesser) if left >= need.lesser else (Gets.COLD, NONE))
        left -= takes
        out.append(Fed(place.thing, gets, takes))
    return Chain(moves, tuple(out))


@dataclass(frozen=True)
class Rates:
    needs: tuple[Effect, ...]
    moving: tuple[Effect, ...]
    feeding: tuple[Effect, ...]
    """What each feed costs."""

    @property
    def read(self) -> tuple[Effect, ...]:
        """All but the needs of a thing that no list has a place for yet."""
        listed = {thing for things in FED.values() for thing in things}
        return *(e for e in self.needs if e.of in listed), *self.moving, *self.feeding


_RATES: Same[Rates] = Same()


def rates_of(catalogue: Catalogue) -> Rates:
    def found() -> Rates:
        said = [e for e in catalogue.effects.values() if e.unit == MEASURES or e.on is On.YIELD and e.op is Do.TIMES]
        return Rates(tuple(e for e in said if e.on in (On.NEED, On.LESSER_NEED)),
                     tuple(e for e in said if e.on in (On.YIELD, On.CAP) and WORKING in e.reaches),
                     tuple(e for e in catalogue.effects.values() if e.on is On.STORE and StateTarget(FEEDS) in e.each))
    return _RATES.of(catalogue, found)


def _acts(plan: Plan, facts: "InForce", effect: Effect) -> bool:
    return facts.holds(effect.when) and not any(facts.holds(e.when) for e in plan.overruled.get(effect.id, ()))


def needs_now(plan: Plan, facts: "InForce") -> dict[str, Need]:
    """The table: what each thing needs this season, whole and lesser, of all that could be on the list."""
    on = {side: {str(e.of): e.amount for e in rates_of(plan.catalogue).needs if e.on is side and _acts(plan, facts, e)} for side in (On.NEED, On.LESSER_NEED)}
    return {thing: Need(exact(whole), exact(on[On.LESSER_NEED][thing])) for thing, whole in on[On.NEED].items()}


def exact(amount: object) -> Fraction:
    assert isinstance(amount, Fraction)
    return amount


def moves_now(plan: Plan, facts: "InForce") -> Fraction:
    rates = [e for e in rates_of(plan.catalogue).moving if _acts(plan, facts, e)]
    whole = sum((exact(e.amount) for e in rates if e.on is On.YIELD and e.op in (Do.SET, Do.ADD) and not e.each), NONE)
    whole = min([whole, *(exact(e.amount) for e in rates if e.on is On.CAP)])
    for e in rates:
        if e.op is Do.TIMES:
            whole *= exact(e.amount)
    drawn = sum((exact(e.amount) * number(facts.state(t.state)) for e in rates for t in e.each if isinstance(t, StateTarget)), NONE)
    return max(NONE, whole + drawn)


def order_now(plan: Plan, facts: "InForce") -> tuple[Place, ...]:
    """Everything that could be fed, in its place, whether or not the table has a need for it."""
    out = list(BASES[str(facts.state(ORDER_IS) or "nothing")])
    if not out:
        return ()
    joins = (("third", THIRD.get(str(facts.state("o_hand")))), ("fourth", "sick"), ("fifth", facts.state("fifth_is")), ("sixth", facts.state("sixth_is")))
    for which, thing in joins:
        if thing and facts.state(f"{which}_can"):
            at = {"first": 0, "ahead": len(out) - 1}.get(str(facts.state(f"{which}_at")), len(out))
            out.insert(at, Place(str(thing)))
    return tuple(out)


@dataclass(frozen=True)
class Ruled:
    """The states of OF_THE_ORDER that a catalogue has."""

    rules: Mapping[StateId, Cases[Value]]
    reads: Mapping[StateId, tuple[Name, ...]]
    known: dict[object, Value]


KEEPS = 1000
_RULED: Same[Ruled] = Same()


def ruled_of(catalogue: Catalogue) -> Ruled:
    def found() -> Ruled:
        rules = {s.id: s.rule for s in catalogue.states.values() if s.id in OF_THE_ORDER and s.rule is not None}
        return Ruled(rules, {name: tuple({n: None for case in rule for n in sorted(case.when.reads, key=str)}) for name, rule in rules.items()}, {})
    return _RULED.of(catalogue, found)


class InForce:
    """The facts, but for the order as the last light found it and the feeds that were paid for. What the sheets rule from the order is read from
    those too."""

    def __init__(self, plan: Plan, facts: KeptFacts, settings: Mapping[StateId, Value], feeds: int) -> None:
        self.facts, self.says, self.ruled = facts, {**settings, FEEDS: feeds}, ruled_of(plan.catalogue)

    def value(self, name: Name) -> Value | frozenset[str]:
        fact, ident = name
        if fact is not Fact.STATE:
            return self.facts.value(name)
        state = StateId(ident)
        if state not in self.says and state in self.ruled.rules:
            self.says[state] = self._ruled(state)
        return self.says[state] if state in self.says else self.facts.value(name)

    def _ruled(self, state: StateId) -> Value:
        """Kept by all that it is read from: the rules are long, and the same few answers come again and again."""
        read = self.ruled.reads[state]
        key = state, tuple((type(value), value) for value in map(self.value, read))
        if key not in self.ruled.known:
            if len(self.ruled.known) >= KEEPS:
                self.ruled.known.clear()
            self.ruled.known[key] = first(self.ruled.rules[state], self.holds)
        return self.ruled.known[key]

    def holds(self, when: Condition) -> bool:
        return holds(when, self.value)

    def state(self, name: str) -> Value | frozenset[str]:
        return self.value((Fact.STATE, name))


_WORKED: Same[dict[object, Chain | None]] = Same()


def chain_of(plan: Plan, facts: KeptFacts, settings: Mapping[StateId, Value], feeds: int) -> Chain | None:
    """None before the first working stands, and in a catalogue that has none."""
    if ORDER_IS not in plan.catalogue.states or not facts.holds(STANDS):
        return None
    known = _WORKED.of(facts.stands, dict[object, Chain | None])
    key = tuple(sorted(settings.items(), key=lambda s: s[0])), feeds
    if key not in known:
        now = InForce(plan, facts, settings, feeds)
        needs = needs_now(plan, now)
        known[key] = shared(moves_now(plan, now), tuple(p for p in order_now(plan, now) if p.thing in needs), needs, facts.holds(SECOND))
    return known[key]
