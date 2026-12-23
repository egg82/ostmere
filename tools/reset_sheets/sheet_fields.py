"""Check the fields a build reads against the lists they come from: pages, pictures, spots and the vocabulary of what a rate acts on."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

from sheet_model import Record, Sheet, change_of, shared
from sheet_pieces import problems as pieces
from sheet_standing import problems as standing

OPEN: dict[str, set[None]] = {"per": {None}, "scope": {None}}
"""What may be left as null."""
PLAYS = ("once", "bed", "music", "silence", "stop")


def problems(sheets: list[Sheet], root: Path) -> list[str]:
    pages, pictures = {p["place"] for p in shared(root, "pages")}, {p["picture"] for p in shared(root, "pictures")}
    spots, words = {s["id"] for s in shared(root, "spots")}, defaultdict[str, set[str | None]](set)
    for word in shared(root, "acts-vocabulary"):
        words[word["field"]].add(word["value"])
    out, rates, drawn = list[str](), set[str](), set[str]()
    for sheet in sheets:
        rates |= {f"{sheet.id}/{r['id']}" for r in sheet["rates"]}
        drawn |= {s["id"] for s in sheet["scene"]}
        out += [f"{sheet.id}: scene {s['id']} takes over {r}, which isn't an earlier one" for s in sheet["scene"] for r in s.get("takes_over", []) if r not in drawn]
        out += [f"{sheet.id}: {x}" for x in (*_places(sheet, pages, pictures, spots), *_acts(sheet, words, rates), *_named(sheet))]
    out += _before(sheets)
    ui = shared(root, "ui-words")
    out += twice(ui)
    return out + standing(sheets, ui, {w["id"] for w in ui if w["kind"] == "skill"}) + pieces(sheets, root)


def twice(ui: list[Record]) -> Iterator[str]:
    """Screens get a word by its id, so only a line of the bill and the setting it is named for may share one."""
    kinds = defaultdict[str, list[str]](list)
    for word in ui:
        kinds[word["id"]].append(word["kind"])
    yield from (f"ui-words: {i} is there more than once, as {', '.join(k)}" for i, k in kinds.items() if len(k) > 1 and sorted(k) != ["bill", "setting"])


def _places(sheet: Sheet, pages: set[str], pictures: set[str], spots: set[str]) -> Iterator[str]:
    for kind in ("beats", "offers", "play"):
        yield from (f"{kind} {r['id']}: no page called {r.get('place')}" for r in sheet[kind] if r.get("place") not in pages)
    yield from (f"beats {b['id']}: no picture called {b.get('backdrop')}" for b in sheet["beats"] if b.get("backdrop") not in pictures)
    sides: list[tuple[str, Record]] = [(p["person"], p[side]) for p in sheet["people"] for side in ("day", "night") if p[side]]
    for who, side in [*sides, *((s["id"], s) for s in sheet["scene"])]:
        spot: str | list[Record] | None = side.get("spot")
        cases: list[str | None] = [c["spot"] for c in spot] if isinstance(spot, list) else [spot]
        yield from (f"{who}: no spot called {c}" for c in cases if c not in spots)
    yield from (f"line {x['id']}: its tap needs a name and a spot in a picture" for x in sheet["lines"] if "tap" in x and not _tap(x["tap"], spots))
    yield from (f"screen {s['id']}: a caption goes on a sound that plays, in words" for s in sheet["screen"]
                if "caption" in s and ("sound" not in s or s.get("plays") not in ("once", "bed") or not _said(s["caption"])))
    yield from (f"screen {s['id']}: a sound can't play as {s.get('plays')}" for s in sheet["screen"] if "sound" in s and s.get("plays") not in PLAYS)


def _named(sheet: Sheet) -> Iterator[str]:
    """A rate that pays after another's hours, and an answer whose cost a rate takes, each name one of their own sheet."""
    own = {r["id"] for r in sheet["rates"]}
    yield from (f"rate {r['id']}: it can't pay after {r['after']}" for r in sheet["rates"] if "after" in r and not (r["after"]["rate"] in own and r["after"]["days"] > 0))
    for offer in sheet["offers"]:
        answers: list[Record] = [*offer["answers"], *change_of(offer)["answers"]]
        yield from (f"offer {offer['id']}: no rate here called {a['claimed_by']}" for a in answers if "claimed_by" in a and a["claimed_by"] not in own)


def _said(caption: str | list[Record] | None) -> bool:
    """Words, or a list of cases that always comes to some."""
    if isinstance(caption, list):
        return bool(caption) and caption[-1].get("when") == "always" and all(str(c.get("caption") or "").strip() for c in caption)
    return bool((caption or "").strip())


def _before(sheets: list[Sheet]) -> Iterator[str]:
    """What is read from a record further down needs one there that says it for itself."""
    said: set[tuple[str, str, str]] = set()
    for sheet in sheets:
        for n, record in reversed(list(enumerate(sheet["people"], 1))):
            who, own = record["person"], list[tuple[str, str, str]]()
            for side in ("day", "night"):
                here: Record = record[side] or Record()
                before: dict[str, str] = here.get("before") or dict[str, str]()
                yield from (f"{sheet.id}: people {n}, {who}: no earlier {there} to read its {part} from" for part, there in before.items() if (who, there, part) not in said)
                own += [(who, side, part) for part in ("spot", "pose") if record[side] and part not in before]
            said |= set(own)


def _tap(tap: Record | bool, spots: set[str]) -> bool:
    return isinstance(tap, dict) and set(tap) == {"name", "spot"} and bool(str(tap["name"]).strip()) and tap["spot"] in spots - {"follows", "work", "none"}


def _acts(sheet: Sheet, words: dict[str, set[str | None]], rates: set[str]) -> Iterator[str]:
    paid: list[tuple[str, list[Record]]] = [(f"card {c['id']}", c.get("pays") or list[Record]()) for c in sheet["play"]]
    pays = [(name, p) for name, entries in paid for p in entries]
    for name, record in [*((f"rate {r['id']}", r) for r in sheet["rates"]), *pays]:
        acts: Record = record.get("acts") or Record()
        for key in ("on", "op", "of", "per", "scope", "for", "in"):
            if (key == "on" or key in acts) and acts.get(key) not in words[key] | OPEN.get(key, set()):
                yield f"{name}: {key} {acts.get(key)} isn't in the vocabulary"
        yield from (f"{name}: takes over {r}, which isn't an earlier rate" for r in record.get("takes_over", list[str]()) if r not in rates)
        if record.get("amount") is None:
            yield f"{name}: no amount"
