"""A stored town as this build reads it, for everybody who plays one on. While a deploy rolls, and after a rollback, a town can have been
written by a later build of the same format, which may have a card, beat, question or effect more in a stretch already released
(content/reset/sheets/format.md, "Changing a released stretch"). No id that a release had is ever taken out (EN77), so a name that the catalogue lacks is
a later build's, and the town is that build's to play."""
from collections.abc import Iterator, Mapping
from dataclasses import fields, is_dataclass
from functools import cache
from types import NoneType, UnionType
from typing import Any, NewType, TypeAliasType, Union, get_args, get_origin, get_type_hints

from ...design.catalogue import Catalogue
from ...design.ids import BeatId
from ...engine.core.ids import CardId, OfferId
from ...game.page import Look
from ...game.save import LaterFormatError, Save, decode

READ: tuple[Any, ...] = (CardId, BeatId, OfferId)
"""The ids that the rules look up in the catalogue, wherever a save has one. An unknown one of another kind is kept, and
nothing reads it, but for an effect in the two places that `read` names. So is one in a `Look`, where a card that went before the release can still be."""


def read(text: str, catalogue: Catalogue) -> Save:
    """Raises SaveFormatError, and its LaterFormatError for a town that only a later build can play."""
    save = decode(text)
    there: Mapping[Any, Mapping[Any, object]] = {CardId: catalogue.cards, BeatId: catalogue.beats, OfferId: catalogue.questions}
    lacks = {kind.__name__ for kind, name in _named(save, Save) if name not in there[kind]}
    effects = {lift for skill in save.economy.skills.values() for lift in skill.lifts} | {h.work for h in save.economy.hurts if h.work}
    if effects - catalogue.effects.keys():
        lacks.add("EffectId")
    if lacks:
        raise LaterFormatError(f"the save names what this build's catalogue lacks: {', '.join(sorted(lacks))}")
    return save


def _named(value: Any, hint: Any) -> Iterator[tuple[Any, str]]:
    """Each id of READ in `value`, with its type, by the save's own type hints."""
    hint = _one(hint)
    if value is None or not _can_name(hint):
        return
    if isinstance(hint, NewType):
        yield hint, value
    elif is_dataclass(value):
        for name, of in _fields(type(value)):
            yield from _named(getattr(value, name), of)
    elif get_origin(hint) is Mapping:
        key, each = get_args(hint)
        for k, v in value.items():
            yield from _named(k, key)
            yield from _named(v, each)
    else:
        parts = list[Any](get_args(hint))
        for i, v in enumerate(value):
            yield from _named(v, parts[i] if len(parts) > 1 and parts[1] is not ... else parts[0])


@cache
def _one(hint: Any) -> Any:
    """The type under its aliases, and without its None."""
    while isinstance(hint, TypeAliasType):
        hint = hint.__value__
    some = [part for part in get_args(hint) if part is not NoneType] if get_origin(hint) in (Union, UnionType) else []
    return _one(some[0]) if len(some) == 1 else hint


@cache
def _can_name(hint: Any) -> bool:
    """False too for an id that may be of one of two kinds: which it is can't be told."""
    if isinstance(hint, NewType) or hint is Look:
        return hint in READ
    if is_dataclass(hint):
        return bool(_fields(hint))
    parts = [_one(part) for part in get_args(hint)]
    return any(_can_name(p) for p in parts if get_origin(hint) not in (Union, UnionType) or is_dataclass(p))


@cache
def _fields(kind: Any) -> tuple[tuple[str, Any], ...]:
    hints = get_type_hints(kind)
    return tuple((f.name, hints[f.name]) for f in fields(kind) if _can_name(_one(hints[f.name])))
