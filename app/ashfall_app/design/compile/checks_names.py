"""Every name a record reads or reaches is there, and in its own or an earlier stretch (EN1)."""
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import fields, is_dataclass, replace
from fractions import Fraction
from functools import cache
from typing import Any, TypeGuard

from ..cards import AddTo, SetTo, Standing
from ..catalogue import Catalogue
from ..conditions import ALWAYS, Atom, Condition, Fact, Join, Name, Not, Op
from ..effects import BillTarget, CardTarget, CrewTarget, PersonTarget, SceneTarget, StateTarget, StoreTarget
from ..ids import EffectId, StateId, StretchId, SumId
from ..records import Beat, Close, Line, Slot, StateKind
from ..sets import set_problems
from ..sum_language import Ref, nodes
from .source import is_record

GAMES = {Fact.STATE: ("away", "just_back"), Fact.DAYS: ("start",), Fact.VISITED: ("start",)}
"""Names format.md gives every condition, with no record."""
type Homes = Mapping[Fact, Mapping[str, int]]


def _is_tuple(value: object) -> TypeGuard[tuple[Any, ...]]:
    return isinstance(value, tuple)


def _held(value: Any) -> Iterable[Any]:
    """What a tuple or a mapping holds, and nothing for a plain value."""
    return value.values() if is_record(value) else value if _is_tuple(value) else ()


@cache
def _parts(kind: type) -> tuple[str, ...]:
    return tuple(f.name for f in fields(kind))


def conditions(value: Any, *, later: bool = False) -> Iterator[tuple[Condition, bool]]:
    """Each condition in a record, and whether it may name a later sheet's, as only `retired_by` may,
    with the `share_to` that is read while it holds."""
    if isinstance(value, Atom | Not | Join):
        yield value, later
    elif is_dataclass(value):
        for name in _parts(type(value)):
            held = getattr(value, name)
            if held is not None and not isinstance(held, str | int | Fraction):
                yield from conditions(held, later=later or isinstance(value, Standing) and name in ("retired_by", "share_to"))
    else:
        for inner in _held(value):
            yield from conditions(inner, later=later)


def atoms(when: Condition) -> Iterator[Atom]:
    if isinstance(when, Atom):
        yield when
    else:
        for part in (when.part,) if isinstance(when, Not) else when.parts:
            yield from atoms(part)


def _is_sets(value: Any) -> bool:
    held = list(_held(value)) if is_record(value) else []
    return bool(held) and all(isinstance(v, SetTo | AddTo) for v in held)


def _homes(made: Catalogue) -> Homes:
    order = {s.id: s.order for s in made.stretches}
    states = {str(i): order.get(s.stretch, -1) for i, s in made.states.items()}
    beats = {str(i): order[r.stretch] for i, r in made.beats.items()}
    cards = {str(i): order[r.stretch] for i, r in made.cards.items()}
    asked = {str(i): order[r.stretch] for i, r in made.questions.items()}
    since = {**asked, **cards, **beats}
    homes: dict[Fact, dict[str, int]] = {
        Fact.STATE: {**states}, Fact.SEEN: {**beats}, Fact.WAITS: {**beats}, Fact.SIGN: {**beats}, Fact.OPEN: {**asked}, Fact.DAYS: {**since},
        Fact.VISITED: {**since}, Fact.OPENED: {str(i): n for i, n in order.items()}} | {
            f: {**cards} for f in (Fact.DONE, Fact.STAGE, Fact.SENT, Fact.PARTY)}
    for fact, names in GAMES.items():
        homes[fact] |= dict.fromkeys(names, -1)
    return homes


def _records(made: Catalogue) -> Iterator[tuple[str, int, Any]]:
    """Each record with its name and its stretch's place. The bill serves every stretch."""
    order = {str(s.id): s.order for s in made.stretches}
    for s in made.stretches:
        yield f"{s.id}/stretch", s.order, s
    for kind in (made.states, made.beats, made.questions, made.cards):
        for i, r in kind.items():
            yield f"{r.stretch}/{i}", order.get(r.stretch, -1), r
    for group in made.lines.values():
        yield from ((f"{n.stretch}/{n.id}", order[n.stretch], n) for n in group)
    yield from ((f"{c.stretch}/{c.crew}", order[c.stretch], c) for c in made.crews)
    yield from ((f"{s.stretch}/{s.kind}/{s.id}", order.get(s.stretch, len(order)), s) for s in made.screens)
    yield from ((i, order[at], e) for i, e in made.effects.items() if (at := i.partition("/")[0]) in order)
    yield from ((f"bill/{b.id}", len(order), b) for b in made.bill)
    yield from ((f"{r.stretch}/carried/{r.id}", len(order), r) for r in made.carried)


def _bars(closes: list[tuple[int, Close]], untils: Mapping[str, Condition], name: str, at: int, record: Any) -> list[Condition]:
    """What later stretches' `closes` (EN34) and its own carried row's `until` put at the end of this record's conditions."""
    talk = isinstance(record, Line) and record.where in (Slot.CHATTER, Slot.NAG, Slot.JOURNAL, Slot.SCREEN)
    bare = name.rpartition("/")[2]
    bars: list[Condition] = [Not(c.when) for order, c in closes if order > at
                             if bare in (*c.questions, *c.cards) or talk and record.stretch in c.talk]
    return [*bars, Not(untils[name])] if name in untils else bars


def _own(when: Condition, bars: list[Condition]) -> Condition:
    """Without the bars at its end, each once."""
    parts, left = when.parts if isinstance(when, Join) and when.every else (when,), list(bars)
    while parts and parts[-1] in left:
        left.remove(parts[-1])
        parts = parts[:-1]
    return Join(True, parts)


def _hushers(made: Catalogue, hush: Condition) -> Iterator[str]:
    """A hush reads states that hush, of any stretch (EN12)."""
    for atom in atoms(hush):
        state = made.states.get(StateId(atom.name)) if atom.fact is Fact.STATE else None
        if state is None or state.hushes is None:
            yield f"is hushed by {atom.fact.value}:{atom.name}, which is no state that hushes"


def _rates(made: Catalogue, name: SumId) -> set[EffectId]:
    found = made.sums.get(name)
    return {EffectId("/".join(n.parts)) for n in nodes(found.body) if isinstance(n, Ref) and n.kind == "rate"} if found else set()


def _blank_cases(made: Catalogue, order: Mapping[StretchId, int], line: Line,
                 at: int) -> Iterator[tuple[Condition, frozenset[Name], list[str]]]:
    """Each case of a line's blanks, the later names it may read, and each later rate it may not name. A blank looks ahead
    only to a later rate that takes over one it names, and to what that rate's `when` reads (EN1)."""
    for blank in line.blanks.values():
        here = {i for c in blank.sum for i in _rates(made, c.value) if order[StretchId(i.partition("/")[0])] <= at}
        for case in blank.sum:
            may, wrong = set[Name](), list[str]()
            for i in sorted(_rates(made, case.value) - here):
                if here.intersection(made.effects[i].takes_over):
                    may |= {(a.fact, a.name) for a in atoms(made.effects[i].when)}
                else:
                    wrong.append(f"names rate {i}, which a later stretch has")
            yield case.when, frozenset(may), wrong


def names(made: Catalogue) -> Iterator[str]:
    homes, seen = _homes(made), dict[tuple[int, int, bool], list[str]]()
    order = {s.id: s.order for s in made.stretches}
    closes = [(s.order, c) for s in made.stretches for c in s.closes]
    untils = {f"{r.stretch}/{r.id}": r.until for r in made.carried if r.until is not None}
    for name, at, record in _records(made):
        bars = _bars(closes, untils, name, at, record)
        if isinstance(record, Beat | Line):
            yield from (f"{name}: {p}" for p in _hushers(made, record.hush))
            record = replace(record, hush=ALWAYS)
        if isinstance(record, Line) and record.blanks:
            for when, may, wrong in _blank_cases(made, order, record, at):
                last = len(made.stretches)
                wrong += [p for a in atoms(when) if (p := _wrong(made, homes, a, last if (a.fact, a.name) in may else at))]
                yield from (f"{name}: {p}" for p in wrong)
            record = replace(record, blanks={})
        for when, later in conditions(record):
            own = _own(when, bars) if bars else when
            key = (id(own), at, later)
            if bars or key not in seen:
                found = [p for a in atoms(own) if (p := _wrong(made, homes, a, len(made.stretches) if later else at))]
                if not bars:
                    seen[key] = found
            else:
                found = seen[key]
            yield from (f"{name}: {p}" for p in found)


def _wrong(made: Catalogue, homes: Homes, atom: Atom, at: int) -> str | None:
    if atom.fact not in homes:
        return f"reads {atom.fact.value}:{atom.name}, a kind of name this check has no list of"
    home = homes[atom.fact].get(atom.name)
    if home is None:
        return f"reads {atom.fact.value}:{atom.name}, which isn't there"
    if home > at:
        return f"reads {atom.fact.value}:{atom.name}, which a later stretch has"
    if atom.op in (Op.IS, Op.IS_NOT) and atom.fact is Fact.SENT and atom.against not in made.people:
        return f"reads {atom.name}={atom.against}, who is nobody"
    state = made.states.get(StateId(atom.name)) if atom.fact is Fact.STATE else None
    if state and state.kind is StateKind.CHOICE and atom.op in (Op.IS, Op.IS_NOT) and atom.against not in state.values:
        return f"reads {atom.name}={atom.against}, which it never is"
    return None


def given(made: Catalogue) -> Iterator[str]:
    """Every `sets` gives a state that is there a value it has (EN10)."""
    def found(value: Any) -> Iterator[Any]:
        if _is_sets(value):
            yield value
        elif is_dataclass(value) and not isinstance(value, Atom | Not | Join):
            for f in fields(value):
                yield from found(getattr(value, f.name))
        elif isinstance(value, tuple):
            for inner in _held(value):
                yield from found(inner)

    for name, _, record in _records(made):
        for sets in found(record):
            yield from (f"{name}: {p}" for p in set_problems(sets, made.states))


def reached(made: Catalogue) -> Iterator[str]:
    """Everything an effect names is a record. What starts with `game:` belongs to the economy."""
    crews, bills = {c.crew for c in made.crews}, {b.id for b in made.bill}
    for e in made.effects.values():
        for t in (*e.reaches, *e.within, *e.each):
            match t:
                case CardTarget(): there = t.card in made.cards
                case SceneTarget(): there = t.beat in made.beats
                case StoreTarget(): there = t.store in made.stores or t.store.startswith("game:")
                case PersonTarget(): there = t.person in made.people
                case CrewTarget(): there = t.crew in crews
                case StateTarget(): there = t.state in made.states
                case BillTarget(): there = t.line in bills
                case _: there = True
            if not there:
                yield f"{e.id}: names {t}, which isn't there"


