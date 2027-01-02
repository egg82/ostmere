"""The sheets read as plain JSON, apart from the compile code: each record in one normal form that a compiled one can be
turned back into. A number is a Fraction, a condition a tree of tuples, a field that may be a list of cases always one."""
import ast
import json
import re
from collections import defaultdict
from collections.abc import Iterator, Mapping
from fractions import Fraction
from typing import Any, TypeGuard

type Rows = dict[str, list[tuple[str, dict[str, Any]]]]

ATOM = re.compile(r"[A-Za-z_][\w.\-]*(?::[\w.\-]+)?(?:\s*(?:!=|>=|<=|=|<|>)\s*[\w.\-]+)?")
CONDITIONS = {"when", "until", "opens", "ends", "fixed", "odds_known", "retired_by", "joins", "leaves", "held", "waits", "bill_from", "ash", "closed"}
CASES = {"inputs": "inputs", "work_hh": "work_hh", "skill": "skill", "hours_out": "hours", "odds": "odds", "slots": "slots", "share_to": "card",
         "values": "values", "cost": "cost", "grey": "line", "source": "source", "backdrop": "picture"}
"""A field that may be a list of cases, and the key its value has in one."""
DRAWN = {"spot": "spot", "caption": "caption", "instead": "spot", "name": "name", "picture": "picture"}
"""The same on a page's record, where one value stays as it is, and a card's `spot`."""
NUMBERS = {"amount", "work_hh", "hours", "odds", "slots", "seq", "stones", "days", "sized_hh", "cart_days", "by_itself", "load", "least",
           "stages", "stage", "order", "upto", "size", "by", "hands", "level"}
NOTES = {
    "stretch": "hands_per_visit hands_source visits limit tinker starts_with title",
    "states": "about read_later", "beats": "where picture serves", "offers": "where serves",
    "play": "source who_words by_tap", "lines": "from", "rates": "what source alone", "crews": "source open", "people": "job sprite",
    "scene": "at art", "screen": "why sound", "handover": "from", "pages": "why", "pictures": "shows art", "pieces": "shows how",
    "spots": "when during", "ui-words": "where serves from", "sum-names": "means", "bill": "", "sums": "", "poses": "wants", "scenes": "wants", "files": "",
    "carried": "", "thresholds": "source", "opens": "source", "needs": "source", "town-needs": "source",
}
"""Words for people and where a thing came from, which format.md gives no part in the game; and by_tap, alone and open, which
wait for systems that aren't built (census.DROPPED)."""


def rows(files: Mapping[str, str]) -> Rows:
    out: Rows = defaultdict(list)
    for path in sorted(files):
        folder, _, name = path.rpartition("/")
        kind = re.sub(r"(-\d+)?\.jsonl?$", "", name)
        texts = [files[path]] if name.endswith(".json") else files[path].splitlines()
        kind = "town-needs" if kind == "needs" and not folder else kind
        out[kind] += [(folder, json.loads(t, parse_float=Fraction)) for t in texts if t.strip()]
    return out


def is_record(value: object) -> TypeGuard[dict[str, Any]]:
    return isinstance(value, dict)


def is_list(value: object) -> TypeGuard[list[Any]]:
    return isinstance(value, list)


def every(*parts: Any) -> Any:
    """`&`, flat, without what always holds."""
    return _flat("and", parts)


def _flat(sign: str, parts: Any) -> Any:
    out = [q for p in parts for q in (p[1] if p[0] == sign else (p,))]
    return out[0] if len(out) == 1 else (sign, tuple(out))


ALWAYS = every()


def condition(text: str) -> Any:
    if text.strip() == "always":
        return every()
    atoms: list[str] = []

    def named(found: re.Match[str]) -> str:
        atoms.append(re.sub(r"\s", "", found[0]))
        return f"a{len(atoms) - 1}"

    code = ATOM.sub(named, text).replace("!", " not ").replace("&", " and ").replace("|", " or ")

    def tree(node: ast.expr) -> Any:
        if isinstance(node, ast.BoolOp):
            return _flat("and" if isinstance(node.op, ast.And) else "or", [tree(v) for v in node.values])
        if isinstance(node, ast.UnaryOp):
            return "not", tree(node.operand)
        assert isinstance(node, ast.Name)
        atom = atoms[int(node.id[1:])]
        return every() if atom == "always" else ("atom", atom)

    return tree(ast.parse(code.strip(), mode="eval").body)


def number(value: Any) -> Any:
    """`game`, `all`, `room`, a state's name: a word stays one."""
    if value is None or isinstance(value, bool) or isinstance(value, str) and not re.fullmatch(r"-?[\d.]+(/\d+)?", value):
        return value
    return Fraction(value)


def normal(value: Any, key: str = "") -> Any:
    listed = is_list(value) and bool(value) and is_record(value[0]) and "when" in value[0]
    if (key in CASES or key in DRAWN and listed) and value is not None:
        inner = (CASES | DRAWN)[key]
        given: list[dict[str, Any]] = value if listed else [{"when": "always", inner: value}]
        return [{"when": condition(c["when"]), inner: _plain(c[inner], inner)} for c in given]
    return _plain(value, key)


def _plain(value: Any, key: str) -> Any:
    if key in ("inputs", "cost", "brings", "makes_each"):
        return {k: number(v) for k, v in value.items()}
    if key == "sets":
        return value
    if is_record(value):
        return {k: normal(v, k) for k, v in value.items()}
    if is_list(value):
        return [_plain(v, "" if is_record(v) or key == "waits" else key) for v in value]
    if key in CONDITIONS and isinstance(value, str):
        return condition(value)
    return number(value) if key in NUMBERS else value


def full(value: Any) -> Any:
    """Without what says nothing: null, false, `always`, and empty lists and objects. A record of `sets` is kept whole."""
    if is_record(value):
        inner = {k: v if k == "sets" else full(v) for k, v in value.items()}
        return {k: v for k, v in inner.items() if _says(v)}
    if is_list(value):
        return [full(v) for v in value]
    return value


def _says(value: Any) -> bool:
    if value is None or value is False:
        return False
    return not isinstance(value, list | dict | tuple) or value not in ([], {}, [{}], ALWAYS)


def said(kind: str, record: dict[str, Any]) -> dict[str, Any]:
    """A state's `values` and a sound's `ends` are lists of names, a note's `beside` names one thing, a carried choice's `values` pairs answers
    with values, and a level's `ends` is a number, and not
    the cases and the condition those words are elsewhere."""
    names = {k: record[k] for k in ("values", "ends", "beside") if kind in ("states", "screen", "carried") and k in record}
    names |= {"ends": number(record["ends"])} if kind == "thresholds" else {}
    return full(normal({k: v for k, v in record.items() if k not in NOTES[kind].split() and k not in names}) | names)


def leaves(value: Any, at: str = "") -> Iterator[tuple[str, Any]]:
    if is_record(value):
        for k, v in value.items():
            yield from leaves(v, f"{at}.{k}")
    elif is_list(value):
        for v in value:
            yield from leaves(v, at)
    else:
        yield at, value


def tally(value: Any) -> tuple[int, int, int]:
    """Numbers, conditions, and everything else."""
    kinds = [2 if isinstance(v, str | bool) or v is None else 1 if isinstance(v, tuple) else 0 for _, v in leaves(value)]
    return kinds.count(0), kinds.count(1), kinds.count(2)
