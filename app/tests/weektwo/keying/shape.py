"""Each chapter's share of the rules' shape (keys.py `own`): today's rules with every number masked, ids and structure kept,
less every entity a chapter after it adds. A saved end loads under rules that add ids (tests/weektwo/widen.py), so an id a
later chapter adds leaves the earlier chapters' keys alone; a later chapter that changes an earlier entity's structure (a
cast pick added to an earlier trigger, a modifier added to an earlier card) re-keys from the chapter that entity is
through, since the play there reads it. A field that is no list of ids (the curve, prestige, the end) is every
chapter's."""
import hashlib
import tomllib
from collections.abc import Sequence
from dataclasses import fields, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from ashfall_app.engine import Rules
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.expand.expansions import with_expansions
from ashfall_app.rules.chapters import merge
from ashfall_app.rules.schema import CLOSING, DAYS, IN_WRITING, OPENING, Chapter, Opening, chapter_ends


def listed(items: Any) -> list[Any]:
    return list(items)


def masked(obj: Any) -> Any:
    """`obj` as nested lists with every number and flag replaced by its type's name: the rules' structure and ids."""
    if isinstance(obj, (bool, int, float)):
        return type(obj).__name__
    if isinstance(obj, Enum):
        return obj.name
    if is_dataclass(obj) and not isinstance(obj, type):
        return [type(obj).__name__, [[f.name, masked(getattr(obj, f.name))] for f in fields(obj)]]
    if isinstance(obj, dict):
        return sorted(([repr(k), masked(v)] for k, v in listed(obj.items())), key=repr)
    if isinstance(obj, (set, frozenset, tuple, list)):
        found = [masked(x) for x in listed(obj)]
        return found if isinstance(obj, (tuple, list)) else sorted(found, key=repr)
    return obj if obj is None or isinstance(obj, str) else repr(obj)


def ids(rules: Rules) -> dict[str, list[str]]:
    """Each field of `rules` that is a tuple of entities with ids, as its ids in rules order."""
    found: dict[str, list[str]] = {}
    for f in fields(rules):
        value = getattr(rules, f.name)
        if isinstance(value, tuple) and value and all(hasattr(x, "id") for x in listed(value)):
            found[f.name] = [str(x.id) for x in listed(value)]
    return found


def id_lists(rules: Rules) -> dict[str, list[tuple[str, str]]]:
    """Each field of `rules` that is a tuple of entities with ids, as (id, its masked form), in rules order."""
    return {name: [(str(x.id), repr(masked(x))) for x in listed(getattr(rules, name))] for name in ids(rules)}


def unlisted(rules: Rules) -> str:
    """The masked form of every field that is not a tuple of entities with ids."""
    lists = ids(rules)
    return repr([[f.name, masked(getattr(rules, f.name))] for f in fields(rules) if f.name not in lists])


def rules_through(opening: Opening, days: Sequence[Path]) -> list[Rules]:
    """For each day file, the rules the opening and the days up to it make, closing included: what to_rules of
    load_opening of those files builds, merged and built unchecked (the loader's tests check the content)."""
    closing = [Chapter.model_validate(tomllib.loads(f.read_text())) for f in CLOSING]
    found: list[Rules] = []
    for state in chapter_ends(opening, tuple(days)):
        for chapter in closing:
            state = merge(state, chapter)
        found.append(build_rules(with_expansions(state)))
    return found


def shapes(last_days: dict[str, Path]) -> dict[str, str]:
    """Each chapter's shape digest, by the last day file it is through (`last_days`), from the files on disk."""
    with OPENING.open("rb") as f:
        opening = Opening.model_validate(tomllib.load(f))
    built = rules_through(opening, (*DAYS, *IN_WRITING))
    return shapes_of(built[-1], {c: built[DAYS.index(last)] for c, last in last_days.items()})


def shapes_of(rules: Rules, through: dict[str, Rules]) -> dict[str, str]:
    """Each chapter's shape digest: the shipped `rules` (the last of `rules_through` every chapter file, those in writing
    included, as tests/daythree/play/content.rules3 loads them) less every id the rules it is through lack."""
    lists, rest = id_lists(rules), unlisted(rules)
    out: dict[str, str] = {}
    for chapter, upto in through.items():
        have = {name: frozenset(xs) for name, xs in ids(upto).items()}
        kept = [[name, [form for i, form in items if i in have.get(name, frozenset())]] for name, items in lists.items()]
        out[chapter] = hashlib.sha256((rest + repr(kept)).encode()).hexdigest()
    return out
