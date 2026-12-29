"""Which stores, people, crews, bill lines, skills and places a compiled record names (ruling 1117). An id is a plain string at
run time, so what it is goes by the declared type of the field it is in, or else by the record's own place for it, never by
what the string says."""
from collections.abc import Iterator, Mapping
from dataclasses import fields, is_dataclass
from enum import Enum
from fractions import Fraction
from functools import cache
from typing import Any, TypeAliasType, TypeVar, Union, cast, get_args, get_origin, get_type_hints

from ...engine.core.ids import SkillId, StoreId
from ..conditions import Atom, Fact, Join, Not
from ..effects import StateTarget
from ..ids import BillId, CrewId, PersonId, PlaceId, SumId
from ..parts.levels import Level, Measures
from ..records import Line, Screen
from ..sum_language import Ref

KINDS: Mapping[object, str] = {StoreId: "store", PersonId: "person", CrewId: "crew", BillId: "bill", SkillId: "skill", PlaceId: "place", SumId: "sum"}
"""A "sum" is none of the six: it is there to be followed."""
SCREENS = {"people": "person", "pages": "place"}
"""The page's records whose own id is one of these, by their kind."""
MEASURED = {Measures.STORE: "store", Measures.SKILL: "skill", Measures.PRACTICE: "skill"}

UNIONS = (Union, type(int | str))

type Named = tuple[str, str]
"""A kind and an id."""


def _bound(hint: Any, given: Mapping[object, object]) -> Any:
    """`hint` with each type variable in it as `given` has it."""
    if isinstance(hint, TypeVar):
        return given.get(hint, hint)
    args = get_args(hint)
    if not args or not getattr(hint, "__parameters__", ()):
        return hint
    return hint[tuple(given.get(p, p) for p in hint.__parameters__)]


@cache
def _arms(hint: Any) -> tuple[Any, ...]:
    """The types that a hint allows, with each alias opened."""
    origin = get_origin(hint)
    if isinstance(hint, TypeAliasType):
        return _arms(hint.__value__)
    if isinstance(origin, TypeAliasType):
        return _arms(_bound(origin.__value__, dict(zip(origin.__type_params__, get_args(hint), strict=True))))
    if origin in UNIONS:
        return tuple(one for arm in get_args(hint) for one in _arms(arm))
    return (hint,)


@cache
def _inner(hint: object, *origins: type) -> tuple[Any, ...]:
    """The arguments of the arm of `hint` that is one of `origins`."""
    for arm in _arms(hint):
        origin = get_origin(arm)
        if isinstance(origin, type) and issubclass(origin, origins):
            return get_args(arm)
    return ()


def _bare(hint: object) -> bool:
    """A number, a word or a choice and no id: nothing is named in it but by its place (`_placed`)."""
    return all(arm not in KINDS and isinstance(arm, type) and issubclass(arm, (int, str, Fraction, Enum, type(None)))
               for arm in _arms(hint))


@cache
def _declared(record: type, hint: object) -> tuple[tuple[str, object], ...]:
    """Each field that can name something, of a `record` declared to be `hint`, with its own type."""
    given: dict[object, object] = {}
    for arm in _arms(hint):
        if get_origin(arm) is record:
            given = dict(zip(getattr(record, "__type_params__"), get_args(arm), strict=True))
    hints = get_type_hints(record)
    found = ((field.name, _bound(hints[field.name], given)) for field in fields(record))
    return tuple((name, of) for name, of in found if not _bare(of))


def _placed(value: object) -> Iterator[Named]:
    """What a record holds as a bare string, in a place that says what it is."""
    match value:
        case Atom(fact=Fact.UNPAID):
            yield "bill", value.name
        case Atom(fact=Fact.SENT, against=str(person)):
            yield "person", person
        case StateTarget():
            yield "who", value.state   # its value names a person or a crew
        case Ref(kind="store"):
            yield "store", value.parts[0]
        case Line():
            yield "person", value.who
        case Screen() if value.kind in SCREENS:
            yield SCREENS[value.kind], value.id
        case Level() if value.measures in MEASURED:
            yield MEASURED[value.measures], value.of
        case _:
            pass


def _read(when: Atom | Not | Join) -> Iterator[Named]:
    """A condition has no field of an id's type, and most read nothing that names one, so it isn't walked field by field."""
    if not any(fact in (Fact.SENT, Fact.UNPAID) for fact, _ in when.reads):
        return
    if isinstance(when, Atom):
        yield from _placed(when)
    for part in when.parts if isinstance(when, Join) else (when.part,) if isinstance(when, Not) else ():
        yield from _read(part)


def named(value: object, hint: object = object, walked: set[tuple[int, object]] | None = None) -> Iterator[Named]:
    """Every one that `value` names, all the way down. `hint` is the type it is declared to be. A record that many share, as
    conditions do, is read once: give one `walked` to each call over records of one catalogue."""
    walked = set() if walked is None else walked
    if isinstance(value, str):
        yield from ((KINDS[arm], value) for arm in _arms(hint) if arm in KINDS)
    elif isinstance(value, (Atom, Not, Join)):
        yield from _read(value)
    elif is_dataclass(value) and not isinstance(value, type):
        if (id(value), hint) in walked:
            return
        walked.add((id(value), hint))
        yield from _placed(value)
        for name, of in _declared(type(value), hint):
            yield from named(getattr(value, name), of, walked)
    elif isinstance(value, Mapping):
        key, held = _inner(hint, Mapping) or (object, object)
        for k, v in cast(Mapping[object, object], value).items():
            yield from named(k, key, walked)
            yield from named(v, held, walked)
    elif isinstance(value, (tuple, frozenset)):
        args = _inner(hint, tuple, frozenset) or (object,)
        items = cast(tuple[object, ...], value)
        each = args if len(args) > 1 and args[-1] is not Ellipsis else args[:1] * len(items)
        for item, of in zip(items, each, strict=True):
            yield from named(item, of, walked)
