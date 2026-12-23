"""A Catalogue as text and back. What may stand in a file is read off the catalogue's own types: each record, enum, tuple and
mapping is one row that names what it is, equal rows are written once, and a row points only at rows above it. The types
themselves are digested into the header, so text written under other types is refused and never half read."""
import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import fields, is_dataclass
from enum import Enum
from fractions import Fraction
from hashlib import sha256
from typing import Any, TypeAliasType, get_args, get_origin, get_type_hints

from .catalogue import CATALOGUE_FORMAT, Catalogue, CatalogueError

TUPLE, LIST, SET, MAP, FRACTION = "()", "[]", "{}", "{:}", "/"
ENCODE = json.JSONEncoder(ensure_ascii=False, separators=(",", ":")).encode


def _fields(cls: Any) -> tuple[str, ...]:
    return tuple(f.name for f in fields(cls))


def shapes(root: type) -> dict[str, tuple[type, str]]:
    """Every record and enum that `root` can hold, by name, with its fields and their types spelled out."""
    found: dict[str, tuple[type, str]] = {}
    aliases: dict[str, str] = {}

    def spell(t: Any) -> str:
        if isinstance(t, str):
            raise TypeError(f"a type in quotes can't be followed: {t}")
        base, args = get_origin(t) or t, get_args(t)
        name = str(getattr(base, "__name__", base))
        if isinstance(base, TypeAliasType):
            if name not in aliases:
                aliases[name] = ""
                aliases[name] = spell(base.__value__)
        elif isinstance(base, type) and (is_dataclass(base) or issubclass(base, Enum)):
            add(name, base)
        return f"{name}[{','.join(map(spell, args))}]" if args else name

    def add(name: str, cls: Any) -> None:
        if name in found:
            if found[name][0] is not cls:
                raise TypeError(f"two types are named {name}")
            return
        found[name] = cls, ""
        if issubclass(cls, Enum):
            text = " ".join(f"{m.name}={m.value}" for m in cls)
        else:
            hints = get_type_hints(cls)
            text = " ".join(f"{f}:{spell(hints[f])}" for f in _fields(cls))
        found[name] = cls, text

    spell(root)
    return found | {name: (TypeAliasType, text) for name, text in aliases.items()}


SHAPES = shapes(Catalogue)
FIELDS = {name: _fields(cls) for name, (cls, _) in SHAPES.items() if is_dataclass(cls)}


def digest(found: Mapping[str, tuple[type, str]]) -> str:
    return sha256("\n".join([str(CATALOGUE_FORMAT), *(f"{n} {found[n][1]}" for n in sorted(found))]).encode()).hexdigest()


VERSION = digest(SHAPES)


def _kind(value: object) -> type:
    return type(value)


class _Writer:
    def __init__(self) -> None:
        self.rows: list[str] = []
        self.at: dict[str, int] = {}
        """By a row's text, since True and 1 are equal and must stay apart."""
        self.done: dict[int, list[int]] = {}
        """By identity. Everything in it is held by the catalogue being written."""

    def put(self, value: object) -> object:
        if value is None or type(value) in (str, int, bool, float):
            return value
        if id(value) not in self.done:
            text = ENCODE(self.row(value))
            if text not in self.at:
                self.at[text] = len(self.rows)
                self.rows.append(text)
            self.done[id(value)] = [self.at[text]]
        return self.done[id(value)]

    def all(self, values: Iterable[object]) -> list[object]:
        return [self.put(v) for v in values]

    def row(self, value: Any) -> list[object]:
        kind = _kind(value)
        name = kind.__name__
        if name in SHAPES and SHAPES[name][0] is kind:
            if name not in FIELDS:
                return [name, value.name]
            return [name, *self.all([getattr(value, f) for f in FIELDS[name]])]
        if kind is Fraction:
            return [FRACTION, str(value)]
        if kind is tuple or kind is list:
            return [TUPLE if kind is tuple else LIST, *self.all(value)]
        if kind is frozenset:
            return [SET, *sorted(self.all(value), key=ENCODE)]
        if kind is dict:
            return [MAP, *self.all([part for pair in value.items() for part in pair])]
        raise TypeError(f"no catalogue type holds a {name}")


def dump(made: Catalogue) -> str:
    """The header, then a row a line. The last row is the catalogue."""
    writer = _Writer()
    writer.put(made)
    return "\n".join([json.dumps({"version": VERSION, "sheets": made.digest, "rows": len(writer.rows)}), *writer.rows, ""])


def _member(cls: type[Enum]) -> Callable[[list[Any]], object]:
    return lambda v: cls[v[0]]


def _record(cls: Any) -> Callable[[list[Any]], object]:
    size = len(_fields(cls))

    def make(v: list[Any]) -> object:
        if len(v) != size:
            raise ValueError(f"{cls.__name__} has {size} fields, not {len(v)}")
        return cls(*v)
    return make


MAKERS: dict[str, Callable[[list[Any]], object]] = {
    TUPLE: tuple, LIST: list, SET: frozenset, FRACTION: lambda v: Fraction(v[0]),
    MAP: lambda v: dict(zip(v[::2], v[1::2], strict=True)),
    **{name: _member(cls) if issubclass(cls, Enum) else _record(cls) for name, (cls, _) in SHAPES.items()
       if cls is not TypeAliasType}}


def load(text: str) -> Catalogue:
    """The catalogue `dump` was given. Raises CatalogueError for anything else."""
    head, *body = text.split("\n")
    try:
        header = json.loads(head)
        version, count = str(header["version"]), header["rows"]
    except (ValueError, KeyError, TypeError) as fault:
        raise CatalogueError(("not a compiled catalogue: its first line isn't a catalogue's header",)) from fault
    if version != VERSION:
        raise CatalogueError((f"compiled under other types ({version[:12]}, and this build reads {VERSION[:12]}): "
                              "compile the sheets again",))
    if len(body) != count + 1 or body.pop():
        raise CatalogueError((f"cut short or added to: its header says {count} rows",))
    made: list[Any] = []
    try:
        for line in body:
            kind, *values = json.loads(line)
            made.append(MAKERS[kind]([made[v[0]] if type(v) is list else v for v in values]))
    except (ValueError, KeyError, IndexError, TypeError) as fault:
        raise CatalogueError((f"row {len(made)} can't be read: {type(fault).__name__} {fault}",)) from fault
    if not made or not isinstance(made[-1], Catalogue):
        raise CatalogueError(("its last row isn't a catalogue",))
    return made[-1]
