"""A kind of line the writer writes (Type Object) and its data file. The data holds what code decides for every call:
the lenses and their weights (each lens's share of the calls), the pools a call draws a fact from, and whether a lens
ends on a turn or as a plain record (docs/research/writing/llm-writing.md, "Rules for runtime writing")."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, get_args

Ending = Literal["turn", "record"]
Attrs = Mapping[str, str]
"""One fact as attributes, never a finished phrase: names are single lowercase words, since a key's wording reaches the
line as surely as its value's."""
_WORD = re.compile(r"[a-z]+")
SHIPPED = Path(__file__).with_name("kinds.json")
"""The game's kinds: their moments, pools and lenses are story content, read by code and never shown to the owner."""


@dataclass(frozen=True)
class Lens:
    id: str
    ask: str
    """The angle this call tells the facts from: an instruction, never an example line (an example becomes the shape of
    every reply)."""
    ending: Ending
    """`turn`: ends on a turn the reader completes. `record`: a plain record, allowed only in a `log` kind."""
    weight: int = 1
    """Copies of this lens in the kind's lens bag, so each round of the bag gives it exactly this many draws."""


@dataclass(frozen=True)
class JobKind:
    """`name` is the id logs and budgets key on and never reaches the model; `moment` is what the model is told the
    line is for. `facts` are the facts each job's caller supplies; each pool adds one fact a call, drawn by the bag."""

    name: str
    moment: str
    lenses: tuple[Lens, ...]
    facts: tuple[str, ...] = ()
    pools: Mapping[str, tuple[Attrs, ...]] = field(default_factory=dict[str, tuple[Attrs, ...]])
    log: bool = False
    """An event-log kind, the only kind whose lenses may ask for a plain record."""
    max_words: int = 25

    def __post_init__(self) -> None:
        if problems := _problems(self):
            raise ValueError(f"job kind {self.name}: {'; '.join(problems)}")


def _problems(kind: JobKind) -> list[str]:
    out: list[str] = []
    ids = [lens.id for lens in kind.lenses]
    if not ids or len(set(ids)) != len(ids):
        out.append("needs at least one lens, each id once")
    out += [f"lens {lens.id}: weight below 1" for lens in kind.lenses if lens.weight < 1]
    out += [f"lens {lens.id}: ending {lens.ending!r}" for lens in kind.lenses if lens.ending not in get_args(Ending)]
    if not kind.log:
        out += [f"lens {lens.id}: a record lens outside a log kind" for lens in kind.lenses if lens.ending == "record"]
    names = [*kind.facts, *kind.pools]
    if len(set(names)) != len(names):
        out.append("a fact named twice")
    attrs = [a for items in kind.pools.values() for item in items for a in item]
    out += [f"{n!r} is not a single lowercase word" for n in [*names, *attrs] if not is_word(n)]
    out += [f"pool {p} is empty" for p, items in kind.pools.items() if not items]
    if kind.max_words < 1:
        out.append("max_words below 1")
    return out


def is_word(name: str) -> bool:
    return _WORD.fullmatch(name) is not None


_KIND_KEYS = {"moment", "lenses", "facts", "pools", "log", "max_words"}
_LENS_KEYS = {"id", "ask", "ending", "weight"}


def load_kinds(path: Path) -> tuple[JobKind, ...]:
    """Every kind in a data file: an object of kind name to its fields. An unknown key is refused, so a misspelt
    weight cannot quietly fall back to 1."""
    raw: dict[str, dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    return tuple(_kind(name, fields) for name, fields in raw.items())


def _kind(name: str, f: dict[str, Any]) -> JobKind:
    _known(name, f, _KIND_KEYS)
    lenses: list[dict[str, Any]] = f["lenses"]
    for lens in lenses:
        _known(f"{name} lens", lens, _LENS_KEYS)
    pools: dict[str, list[dict[str, str]]] = f.get("pools", {})
    return JobKind(name, f["moment"], tuple(Lens(**lens) for lens in lenses), tuple(f.get("facts", ())),
                   {p: tuple(items) for p, items in pools.items()}, f.get("log", False), f.get("max_words", 25))


def _known(owner: str, fields: dict[str, Any], keys: set[str]) -> None:
    if unknown := set(fields) - keys:
        raise ValueError(f"{owner}: unknown keys {sorted(unknown)}")
