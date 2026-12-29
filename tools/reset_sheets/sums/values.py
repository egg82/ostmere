"""The number a sum gives where no run can change it, `@` assumptions taken as true."""
from __future__ import annotations

from typing import Any

import sheet_conditions as conditions
from sheet_model import Record

from ashfall_app.design.sum_index import Index, answers, item_key, per_hour, split_at
from ashfall_app.design.sum_language import FUNCS, Call, Count, Minus, Node, Num, Ref, Say


def _tri(node: conditions.Node, card: str, assumed: list[str]) -> bool | None:
    """Whether a condition holds once `assumed` is taken as true: True, False, or None where the run still decides."""
    if isinstance(node, conditions.Not):
        got = _tri(node.part, card, assumed)
        return None if got is None else not got
    if isinstance(node, conditions.Join):
        parts = [_tri(p, card, assumed) for p in node.parts]
        stop = not node.every
        return stop if stop in parts else None if None in parts else not stop
    for a in assumed:
        flag = not a.startswith("!")
        name, _, val = a.lstrip("!").partition("=")
        got: int | str | bool | None
        if a.isdigit() and node.kind == "party" and node.name == card:
            got = int(a)
        elif name == "stage" and node.kind == "stage" and node.name == card:
            got = int(val)
        elif name == "sent" and node.kind == "sent" and node.name == card and node.op == "=":
            if node.val == val:
                return True
            continue
        elif node.kind == "state" and node.name == name:
            got = int(val) if val.isdigit() else val or flag
        else:
            continue
        assert got is not None
        if node.op is None:
            return bool(got)
        assert node.val is not None
        if node.op in ("=", "!="):
            return (str(got) == node.val) == (node.op == "=")
        return conditions.OPS[node.op](int(got), int(node.val))
    return None


def _only(x: str | float | list[Record] | None, key: str, card: str, assumed: list[str]) -> Any:
    """What a value, or a list of {"when", key} first match first, comes to if only one value can still hold."""
    if not isinstance(x, list):
        return x
    found: list[Any] = []
    for c in x:
        got = _tri(conditions.parse(c["when"]), card, assumed)
        if got is not False:
            found.append(c[key])
        if got:
            break
    return found[0] if found and all(f == found[0] for f in found) else None


def _input(index: Index, arg: str, at: list[str]) -> Any:
    card, _, item = arg.removesuffix("*all").partition(".")
    inputs: Record | list[Record] = index.cards[card].get("inputs") or {}
    listed = [{"when": c["when"], "n": c["inputs"].get(item)} for c in inputs] if isinstance(inputs, list) else inputs.get(item)
    value = _only(listed, "n", card, at)
    if not arg.endswith("*all"):
        return value
    n = index.cards[card].get("stages")
    return value * n if isinstance(value, (int, float)) and isinstance(n, int) else None


def _cost(index: Index, arg: str, at: list[str]) -> Any:
    offer, answer, item = arg.split(".")
    found: set[Any] = set()
    for a in answers(index.offers[offer]):
        if a["id"] == answer:
            cost: Record | list[Record] = a.get("cost") or {}
            listed = [{"when": c["when"], "n": c["cost"].get(item)} for c in cost] if isinstance(cost, list) else cost.get(item)
            found.add(_only(listed, "n", "", at))
    return found.pop() if len(found) == 1 else None


def _out(index: Index, kind: str, arg: str) -> Any:
    card = index.cards[arg]
    hours = card["hours_out"]
    if isinstance(hours, list) or kind == "flats" or kind == "out" and card.get("crosses"):
        return None
    return hours


def _fixed(ref: str, index: Index) -> float | None:
    """The number a reference stands for if no run can change it, else None."""
    ref, at = split_at(ref)
    kind, _, arg = ref.partition(":")
    head, _, tail = arg.partition(".")
    value: Any = None
    if kind == "rate":
        value = index.rates[arg.partition("/")[0], arg.partition("/")[2]]["amount"]
    elif kind == "work":
        value = index.cards[arg].get("work_hh")
    elif kind == "stages":
        value = index.cards[arg].get("stages")
    elif kind in ("slots", "least"):
        value = _only(index.cards[arg]["who"][kind], "slots", arg, at)
    elif kind in ("makes", "uses"):
        value = per_hour(index.cards[head], kind, tail)
    elif kind == "by_itself":
        value = index.cards[arg]["by_itself"]
    elif kind == "odds":
        odds = next(o for o in index.cards[head]["outcomes"] if item_key(o["id"]) == tail)["odds"]
        found = _only(odds, "odds", head, at)
        value = None if found is None else round(100 * found, 1)
    elif kind in ("out", "there", "flats"):
        value = _out(index, kind, arg)
    elif kind == "input":
        value = _input(index, arg, at)
    elif kind == "cost":
        value = _cost(index, arg, at)
    elif kind in ("pays", "gives", "takes"):
        entries = index.pays(head, tail) if kind == "pays" else [g for g in index.beats[head][kind] if item_key(g["what"]) == tail]
        value = entries[0].get("amount") if len(entries) == 1 else None
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def value(node: Node, index: Index) -> float | None:
    """A parsed sum's number, or None where the run decides."""
    if isinstance(node, Num):
        return float(node.text)
    if isinstance(node, Ref):
        return _fixed(node.text, index)
    if isinstance(node, Count | Say):
        return None
    if isinstance(node, Minus):
        v = value(node.part, index)
        return None if v is None else -v
    if isinstance(node, Call):
        args = [value(a, index) for a in node.args]
        return None if None in args else FUNCS[node.name](*args)
    a, b = value(node.left, index), value(node.right, index)
    if a is None or b is None or (node.op == "/" and b == 0):
        return None
    return {"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "/": lambda: a / b}[node.op]()
