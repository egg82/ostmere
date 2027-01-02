"""Frozen dataclasses to and from plain JSON values, driven by their type hints, so no field can be left out by hand.

Every field is written, defaults included, but one that says `written: False`, which save.py keeps in a tally. Reading refuses a field that is missing or unknown and a value of another type.
Sets and mappings are written sorted, so a value that was read back has its mappings in that order: nothing may depend on it."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from functools import cache
from typing import Any, NewType, TypeAliasType, Union, get_args, get_origin, get_type_hints

type Json = None | bool | int | str | list["Json"] | dict[str, "Json"]
type Tags = tuple[tuple[type, str], ...]
"""The word that says which class a value is, for each class that shares a union with another. It is written as TAG."""

type Shape = tuple[tuple[str, str], ...]
"""Each place in the text and what is there, with no name of a class, so that renaming one changes nothing."""

TAG = "is"
NONE = type(None)
UNION = type(int | str)
PLAIN = (NONE, bool, int, str)


class ShapeError(ValueError):
    """The value isn't of the type. The message starts with where it is."""


@dataclass(frozen=True)
class Codec:
    write: Callable[[Any], Json]
    read: Callable[[Json, str], Any]
    """The value, and where it is, for the message."""
    shape: Shape


def _under(step: str, part: Codec) -> Shape:
    return tuple((step + at, word) for at, word in part.shape)


def _is_record(kind: Any) -> bool:
    return is_dataclass(kind)


def bare(hint: Any) -> Any:
    """The type under its aliases and NewTypes."""
    while isinstance(hint, TypeAliasType | NewType):
        hint = hint.__value__ if isinstance(hint, TypeAliasType) else hint.__supertype__
    return hint


def members(hint: Any) -> tuple[Any, ...]:
    """Every type of a union, nested ones opened, each once. A lone type is its own only member."""
    hint = bare(hint)
    if get_origin(hint) not in (Union, UNION):
        return (hint,)
    return tuple(dict.fromkeys(m for part in get_args(hint) for m in members(part)))


@cache
def codec(hint: Any, tags: Tags) -> Codec:
    found = members(hint)
    if len(found) > 1:
        return _union(found, tags)
    one: Any = next(iter(found))
    kind: Any = get_origin(one) or one
    args: tuple[Any, ...] = get_args(one)
    if kind in PLAIN:
        return _plain(kind)
    if kind is tuple:
        return _row(codec(args[0], tags)) if args[1:] == (...,) else _fixed(tuple(codec(a, tags) for a in args))
    if kind is frozenset:
        return _set(codec(args[0], tags))
    if kind is Mapping:
        return _mapping(args[0], codec(args[1], tags))
    if isinstance(kind, type) and issubclass(kind, Enum):
        return _enum(kind)
    if _is_record(one):
        return _record(one, tags)
    raise TypeError(f"a save can't hold {hint}")


def _wrong(at: str, want: str, got: object) -> ShapeError:
    return ShapeError(f"{at}: wanted {want}, found {type(got).__name__}")


def _plain(kind: type) -> Codec:
    def same(value: Any, at: str = "value") -> Any:
        if type(value) is not kind:
            raise _wrong(at, kind.__name__, value)
        return value

    return Codec(same, same, (("", kind.__name__),))


def _listed(value: Json, at: str) -> list[Json]:
    if not isinstance(value, list):
        raise _wrong(at, "a list", value)
    return value


def _row(part: Codec) -> Codec:
    def read(value: Json, at: str) -> tuple[Any, ...]:
        return tuple(part.read(v, f"{at}[{i}]") for i, v in enumerate(_listed(value, at)))

    return Codec(lambda value: [part.write(v) for v in value], read, (("", "list"), *_under("[]", part)))


def _fixed(parts: tuple[Codec, ...]) -> Codec:
    def read(value: Json, at: str) -> tuple[Any, ...]:
        row = _listed(value, at)
        if len(row) != len(parts):
            raise ShapeError(f"{at}: wanted {len(parts)} values, found {len(row)}")
        return tuple(p.read(v, f"{at}[{i}]") for i, (p, v) in enumerate(zip(parts, row, strict=True)))

    return Codec(lambda value: [p.write(v) for p, v in zip(parts, value, strict=True)], read,
                 (("", f"list of {len(parts)}"), *(row for i, p in enumerate(parts) for row in _under(f"[{i}]", p))))


def _set(part: Codec) -> Codec:
    if part.shape != (("", "str"),):
        raise TypeError(f"a save's set holds strings, not {part.shape}")

    def read(value: Json, at: str) -> frozenset[Any]:
        row = _listed(value, at)
        out = frozenset(part.read(v, f"{at}[{i}]") for i, v in enumerate(row))
        if len(out) != len(row):
            raise ShapeError(f"{at}: the same value twice")
        return out

    return Codec(lambda value: sorted(value), read, (("", "set of str"),))


def _object(value: Json, at: str) -> dict[str, Json]:
    if not isinstance(value, dict):
        raise _wrong(at, "an object", value)
    return value


def _mapping(key: Any, part: Codec) -> Codec:
    if members(key) != (str,):
        raise TypeError(f"a save's mapping is by string, not {key}")

    def read(value: Json, at: str) -> dict[str, Any]:
        return {k: part.read(v, f"{at}.{k}") for k, v in _object(value, at).items()}

    return Codec(lambda value: {k: part.write(value[k]) for k in sorted(value)}, read,
                 (("", "mapping"), *_under(".*", part)))


def _enum(kind: type[Enum]) -> Codec:
    words = {m.value: m for m in kind}

    def read(value: Json, at: str) -> Enum:
        if not isinstance(value, str) or value not in words:
            raise ShapeError(f"{at}: not one of {sorted(words)}")
        return words[value]

    def write(value: Any) -> Json:
        if type(value) is not kind:
            raise _wrong("value", kind.__name__, value)
        return value.value

    return Codec(write, read, tuple(("", repr(w)) for w in sorted(words)))


def _record(kind: type, tags: Tags, tag: str | None = None) -> Codec:
    hints = get_type_hints(kind)
    parts = {f.name: codec(hints[f.name], tags) for f in fields(kind) if f.metadata.get("written", True)}
    head: dict[str, Json] = {} if tag is None else {TAG: tag}
    names = {*head, *parts}

    def write(value: Any) -> Json:
        if type(value) is not kind:
            raise _wrong("value", kind.__name__, value)
        return head | {name: part.write(getattr(value, name)) for name, part in parts.items()}

    def read(value: Json, at: str) -> Any:
        got = _object(value, at)
        if got.keys() != names:
            raise ShapeError(f"{at}: missing {sorted(names - got.keys())}, unknown {sorted(got.keys() - names)}")
        return kind(**{name: part.read(got[name], f"{at}.{name}") for name, part in parts.items()})

    step = "" if tag is None else f"({tag})"
    return Codec(write, read, (*((("." + TAG, repr(tag)),) if tag else (("", "object"),)),
                               *(row for name, part in parts.items() for row in _under(f"{step}.{name}", part))))


def _union(found: tuple[Any, ...], tags: Tags) -> Codec:
    """Told apart by JSON type, and between classes by TAG."""
    plain: dict[type, Codec] = {kind: _plain(kind) for kind in PLAIN if kind in found}
    classes: list[type] = [kind for kind in found if _is_record(kind)]
    if len(plain) + len(classes) != len(found):
        return _maybe(found, tags)
    words = dict(tags)
    many = len(classes) > 1
    records = {kind: _record(kind, tags, words[kind] if many else None) for kind in classes}
    by_word = {words[kind]: part for kind, part in records.items()} if many else {}
    shape = tuple(sorted(row for p in (*plain.values(), *records.values()) for row in p.shape))
    want = " or ".join(sorted({word for at, word in shape if at in ("", "." + TAG)}))

    def write(value: Any) -> Json:
        part = plain.get(value.__class__) or records.get(value.__class__)
        if part is None:
            raise _wrong("value", want, value)
        return part.write(value)

    def read(value: Json, at: str) -> Any:
        if isinstance(value, dict):
            word = value.get(TAG)
            part = (by_word.get(word) if isinstance(word, str) else None) if many else next(iter(records.values()), None)
        else:
            part = plain.get(type(value))
        if part is None:
            raise _wrong(at, want, value)
        return part.read(value, at)

    return Codec(write, read, shape)


def _maybe(found: tuple[Any, ...], tags: Tags) -> Codec:
    """One type or None."""
    rest = [kind for kind in found if kind is not NONE]
    if len(rest) != 1 or len(found) != 2:
        raise TypeError(f"a save can't tell these apart: {found}")
    part = codec(rest[0], tags)
    return Codec(lambda value: None if value is None else part.write(value),
                 lambda value, at: None if value is None else part.read(value, at),
                 (("", "NoneType"), *part.shape))
