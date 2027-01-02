"""Check the name a player reads for each source of a store's rate: a card, a person or a word of the page's own."""
from __future__ import annotations

from collections.abc import Iterator

from sheet_model import OPENING, Record, Sheet

RUNS = {"hour", "day", "night", "week"}


def problems(sheets: list[Sheet], ui: list[Record], opening: frozenset[str] = frozenset()) -> list[str]:
    """`opening` is the stores that only the opening has. A rate of one may say what it is shown as, and need not."""
    stores = {w["id"] for w in ui if w["kind"] == "item" and w.get("comes_by") != "claim"}
    named = {"card": {c["id"] for s in sheets for c in s["play"]}, "person": {p["person"] for s in sheets for p in s["people"]},
             "word": {w["id"] for w in ui if w["kind"] == "cause"}}
    out = [f"{s.id}: rate {r['id']}: {w}" for s in sheets for r in s["rates"] for w in _wrong(r, stores | (opening if s.id == OPENING and "shown_as" in r else frozenset()), named)]
    finds = {w["id"] for w in ui if w.get("comes_by") == "find"}
    out += [f"{s.id}: rate {r['id']}: {r['acts']['of']} is a find, and nothing runs on it" for s in sheets for r in s["rates"] if r.get("acts", {}).get("of") in finds and (r["acts"]["on"] == "cap" or r["acts"].get("per") in RUNS)]
    used = {r["shown_as"].get("word") for s in sheets for r in s["rates"] if "shown_as" in r}
    return out + [f"ui-words: no rate is shown as {w}" for w in sorted(named["word"] - used)]


def runs(rate: Record, stores: set[str]) -> bool:
    """Whether it is a row of a store's running rate. Hours and carts are no store, `measures` are what a working gives, and a rate that multiplies changes the rows it acts on. One that `draws` what comes in is a row whatever it is `per`."""
    acts: Record = rate.get("acts") or Record()
    return rate.get("draws") == "new" and acts.get("of") in stores or acts.get("on") in ("store", "need", "yield") and acts.get("per") in RUNS and acts.get("of") in stores and acts.get("unit") != "measures" and acts.get("op") not in ("times", "divide")


def _wrong(rate: Record, stores: set[str], named: dict[str, set[str]]) -> Iterator[str]:
    shown: Record | None = rate.get("shown_as")
    floor = (rate.get("acts") or Record()).get("on") == "floor"   # says what it keeps if it has words, and needs none
    if runs(rate, stores) != ("shown_as" in rate) and not floor:
        yield "it changes a store's rate, and nothing says what it is shown as" if shown is None else "it is no part of a store's rate, so it can't be shown as anything"
    elif shown is not None and (len(shown) != 1 or any(k not in named or v not in named[k] for k, v in shown.items())):
        yield f"it can't be shown as {shown}"
