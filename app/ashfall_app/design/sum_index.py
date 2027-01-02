"""What a sum may name in the sheets, and whether one reference names something that is there."""
import re
from collections.abc import Callable, Iterable, Sequence
from typing import Any, ClassVar, Protocol

Record = dict[str, Any]


class Sheet(Protocol):
    """One stretch's records by kind of file."""

    @property
    def id(self) -> str: ...

    def __getitem__(self, kind: str, /) -> list[Record]: ...


class Bad(ValueError):
    """Not in the language, or naming something that isn't there."""


def cases(x: Record | list[Record] | None, key: str) -> list[Record]:
    return [c[key] for c in x] if isinstance(x, list) else [x or {}]


def item_key(words: object) -> str:
    return re.sub(r"[ ,.'-]+", "_", str(words).strip())


def per_hour(card: Record, kind: str, item: str) -> float | None:
    """What a standing card makes in a hand-hour, or uses for one of the first thing it makes."""
    listed: list[Record] = card.get({"makes": "makes", "uses": "takes"}[kind]) or []
    for m in listed:
        if item_key(m["what"]) == item:
            return m["amount"]
    return None


def split_at(ref: str) -> tuple[str, list[str]]:
    """("input:x.y", ["lay_way=piles", "3"]) for input:x.y@lay_way=piles@3."""
    ref, *assumed = ref.split("@")
    return ref, assumed


def answers(offer: Record) -> list[Record]:
    return [*offer["answers"], *(offer.get("change") or {"answers": []})["answers"]]


class Index:
    def __init__(self, sheets: Sequence[Sheet], words: list[Record], names: Iterable[str], people: set[str]) -> None:
        self.names, self.people = set(names), people
        self.items = {w["id"] for w in words if w["kind"] == "item"}
        self.rates = {(s.id, r["id"]): r for s in sheets for r in s["rates"]}
        self.cards = {c["id"]: c for s in sheets for c in s["play"]}
        self.offers = {o["id"]: o for s in sheets for o in s["offers"]}
        self.beats = {b["id"]: b for s in sheets for b in s["beats"]}
        self.states = {st["id"]: st for s in sheets for st in s["states"]}

    def card(self, name: str) -> Record:
        if name not in self.cards:
            raise Bad(f"unknown card {name}")
        return self.cards[name]

    def pays(self, card: str, item: str) -> list[Record]:
        out: list[Record] = []
        for p in self._listed(card, "pays"):
            acts: Record = p.get("acts") or Record()
            if item_key(acts.get("of") or "") == item or item_key(p["what"].split(",")[0]) == item:
                out.append(p)
        return out

    def _listed(self, card: str, key: str) -> list[Record]:
        listed: list[Record] = self.card(card).get(key) or []
        return listed

    def check(self, ref: str) -> None:
        """Raise Bad unless every name in one `kind:arg@...` reference is there."""
        ref, assumed = split_at(ref)
        kind, _, arg = ref.partition(":")
        if assumed:
            self._check_at(kind, assumed)
        if arg.endswith("*all"):
            if kind != "input":
                raise Bad(f"*all only goes on input: {ref}")
            arg = arg[:-4]
        checker = self.CHECKS.get(kind)
        if not checker:
            raise Bad(f"unknown kind {ref}")
        checker(self, kind, arg)

    def _check_at(self, kind: str, assumed: list[str]) -> None:
        if kind not in ("input", "odds", "slots", "cost"):
            raise Bad(f"@ only goes on input, odds, slots and cost: {kind}")
        for a in assumed:
            name, _, val = a.lstrip("!").partition("=")
            if a.isdigit() or name == "stage" and val.isdigit() or name == "sent" and val:
                if kind == "cost":
                    raise Bad(f"@{a} needs a card")
                if name == "sent" and val not in self.people:
                    raise Bad(f"unknown person in @{a}")
                continue
            st = self.states.get(name)
            if not st:
                raise Bad(f"unknown state in @{a}")
            if st["kind"] == "flag" and val or st["kind"] == "count" and not val.isdigit():
                raise Bad(f"@{a} doesn't fit a {st['kind']}")
            if st["kind"] == "choice" and val not in (st.get("values") or []):
                raise Bad(f"{name} has no value {val}")

    def _rate(self, kind: str, arg: str) -> None:
        stretch, slash, rid = arg.partition("/")
        if not slash:
            raise Bad(f"a rate needs its stretch: {kind}:{arg}")
        if (stretch, rid) not in self.rates:
            raise Bad(f"unknown rate {arg}")

    def _input(self, _kind: str, arg: str) -> None:
        card, _, item = arg.partition(".")
        if not any(item in c for c in cases(self.card(card).get("inputs"), "inputs")):
            raise Bad(f"{card} takes no {item}")

    def _cost(self, kind: str, arg: str) -> None:
        parts = arg.split(".")
        if len(parts) != 3 or parts[0] not in self.offers:
            raise Bad(f"bad cost {kind}:{arg}")
        found = [a for a in answers(self.offers[parts[0]]) if a["id"] == parts[1]]
        if not found:
            raise Bad(f"unknown answer {arg}")
        if not any(parts[2] in c for a in found for c in cases(a.get("cost"), "cost")):
            raise Bad(f"{parts[0]}.{parts[1]} costs no {parts[2]}")

    def _card_only(self, kind: str, arg: str) -> None:
        card = self.card(arg)
        if kind in ("stages", "full_days") and not card.get("stages"):
            raise Bad(f"{arg} has no stages")
        if kind == "by_itself" and card.get("by_itself") is None:
            raise Bad(f"{arg} makes nothing by itself")

    def _per_hour(self, kind: str, arg: str) -> None:
        card, _, item = arg.partition(".")
        if per_hour(self.card(card), "makes" if kind == "now" else kind, item) is None:
            raise Bad(f"{card} {kind} no {item}")

    def _out(self, kind: str, arg: str) -> None:
        card = self.card(arg)
        if card.get("hours_out") is None:
            raise Bad(f"{arg} has no hours_out")
        if kind == "flats" and not card.get("crosses"):
            raise Bad(f"{arg} doesn't cross")

    def _who(self, kind: str, arg: str) -> None:
        who = self.card(arg)["who"]
        if not isinstance(who, dict) or kind not in who:
            raise Bad(f"{arg} has no {kind}")

    def _pays(self, _kind: str, arg: str) -> None:
        card, _, item = arg.partition(".")
        if not self.pays(card, item):
            raise Bad(f"{card} pays no {item}")

    def _moved(self, kind: str, arg: str) -> None:
        beat, _, item = arg.partition(".")
        if beat not in self.beats:
            raise Bad(f"unknown beat {beat}")
        moved: list[Record] = self.beats[beat].get(kind) or []
        if not any(item_key((g.get("part") or {"of": g["what"]})["of"]) == item for g in moved):
            raise Bad(f"{beat} {kind} no {item}")

    def _store(self, _kind: str, arg: str) -> None:
        if arg not in self.items:
            raise Bad(f"unknown store {arg}")

    def _when(self, _kind: str, arg: str) -> None:
        if arg != "start" and not any(arg in d for d in (self.beats, self.cards, self.offers)):
            raise Bad(f"unknown beat, card or question {arg}")

    def _odds(self, _kind: str, arg: str) -> None:
        card, _, out = arg.partition(".")
        if not any(item_key(o["id"]) == out for o in self._listed(card, "outcomes")):
            raise Bad(f"{card} has no outcome {out}")

    def _named(self, kind: str, arg: str) -> None:
        if f"{kind}:{arg}" not in self.names:
            raise Bad(f"{kind}:{arg} is not in sum-names.jsonl")


    CHECKS: ClassVar[dict[str, "Callable[[Index, str, str], None]"]] = {
        "rate": _rate, "input": _input, "cost": _cost, "pays": _pays, "leaves": _pays, "gives": _moved, "takes": _moved,
        "work": _card_only, "stages": _card_only, "stage": _card_only, "ready": _card_only, "by_itself": _card_only,
        "makes": _per_hour, "uses": _per_hour, "now": _per_hour, "out": _out, "there": _out, "flats": _out,
        "slots": _who, "least": _who, "store": _store, "cap": _store, "lasts": _store, "stock_lasts": _store,
        "full_days": _card_only, "days": _when, "visited": _when, "odds": _odds, "people": _named, "game": _named,
    }
