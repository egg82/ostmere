"""Check the fields a build reads against the lists they come from, such as the vocabulary of what a rate acts on."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

from opening.check import problems as opening
from sheet_model import OPENING, Record, Sheet, change_of, shared
from sheet_pieces import problems as pieces
from sheet_places import problems as places
from sheet_sources import problems as sources
from sheet_standing import needs
from sheet_standing import problems as standing

OPEN: dict[str, set[None]] = {"per": {None}, "scope": {None}}
"""What may be left as null."""
OPENING_KINDS = ("need", "need_cost", "wait", "clock_end", "upside")
"""Kinds of word that only the opening's screens ask for, each by its kind and its id."""
PLAYS = ("once", "bed", "music", "silence", "stop")
TILE = 40
"""The characters that fit under a card's name on its tile, on two lines."""


def problems(sheets: list[Sheet], root: Path) -> list[str]:
    words = defaultdict[str, set[str | None]](set)
    for word in shared(root / "vocabulary", "acts-vocabulary"):
        words[word["field"]].add(word["value"])
    own = shared(root / OPENING, "targets") if (root / OPENING).exists() else list[Record]()
    targets = [*shared(root / "vocabulary", "targets"), *own]
    here = defaultdict[str, set[str | None]](set, {k: set(v) for k, v in words.items()})
    for row in own:
        here[row["field"]].add(row["phrase"])
    here["per"].add("hand_hour")
    stores = frozenset[str](i for t in own if t["field"] == "of" and t["kind"] == "store" for i in t["ids"])
    out, rates, drawn = list[str](), set[str](), set[str]()
    for sheet in sheets:
        rates |= {f"{sheet.id}/{r['id']}" for r in sheet["rates"]}
        drawn |= {i for s in sheet["scene"] for i in (s["id"], f"{sheet.id}/{s['id']}")}
        out += [f"{sheet.id}: scene {s['id']} draws the fire of {r}, which is no rate" for s in sheet["scene"] for r in s.get("fire_of", []) if r not in rates]
        out += [f"{sheet.id}: scene {s['id']} takes over {r}, which isn't an earlier one" for s in sheet["scene"] for r in s.get("takes_over", []) if r not in drawn]
        out += [f"{sheet.id}: {x}" for x in (*_sounds(sheet), *_acts(sheet, here if sheet.id == OPENING else words, rates), *_named(sheet))]
    out += _before(sheets)
    out += [f"{sheet.id}: sound {s['id']} is of the fire of {r}, which is no rate" for sheet in sheets for s in sheet["screen"] for r in s.get("fire_of", []) if r not in rates]
    out += [f"{sheet.id}: rate {r['id']} cuts {x}, which {'is no rate' if x not in rates else 'only a times can'}" for sheet in sheets for r in sheet["rates"] for x in r.get("cuts", []) if x not in rates or r["acts"]["op"] != "times"]
    ui = shared(root, "ui-words")
    out += [*twice(ui), *crews(sheets, ui), *closed(sheets, ui), *abilities(sheets, shared(root, "abilities")), *claims(sheets, ui), *upsides(sheets, ui), *needs(sheets, shared(root, "needs"), ui)]
    return out + standing(sheets, ui, {w["id"] for w in ui if w["kind"] == "skill"}, stores) + pieces(sheets, root) + places(sheets, root) + sources(sheets, ui, stores) + opening(sheets, ui, targets, root)


def twice(ui: list[Record]) -> Iterator[str]:
    """Screens get a word by its id, so only a line of the bill and the setting it is named for may share one, and the
    words a cause has one after another."""
    rows = defaultdict[str, list[Record]](list)
    for word in ui:
        rows[f"{word['kind']}:{word['id']}" if word["kind"] in OPENING_KINDS else word["id"]].append(word)
    for i, there in rows.items():
        kinds = [w["kind"] for w in there]
        later = set(kinds) == {"cause"} and all("when" in w for w in there[1:])
        if len(there) > 1 and sorted(kinds) != ["bill", "setting"] and not later:
            yield f"ui-words: {i} is there more than once, as {', '.join(kinds)}"


def crews(sheets: list[Sheet], ui: list[Record]) -> Iterator[str]:
    """Every crew with a day of its own has a name for its row, and no name is left over. The opening's crews have no row."""
    want = {f"crew:{c['crew']}" for s in sheets if s.id != OPENING for c in s["crews"]} - {"crew:party", "crew:water_office_clerks"}
    have = {w["id"] for w in ui if w["kind"] == "crew"}
    cards = {c["id"] for s in sheets for c in s["play"]}
    yield from (f"{s.id}: crew {c['crew']} works {i}, which is no card" for s in sheets for c in s["crews"] for i in c.get("works", []) if i not in cards)
    yield from (f"ui-words: {i} is {'missing' if i in want else 'the name of no crew with a row'}" for i in sorted(want ^ have))


def closed(sheets: list[Sheet], ui: list[Record]) -> Iterator[str]:
    """Every crew whose people the player can't move says why, and no other does. The opening's crews have no row."""
    named = [c for s in sheets if s.id != OPENING for c in s["crews"] if c["crew"] not in ("party", "water_office_clerks")]
    opened = {c["crew"] for c in named if c.get("open")}
    yield from (f"crews: {c} is open in one row and not in another" for c in sorted({c["crew"] for c in named if not c.get("open")} & opened))
    want = {f"stays:{c['crew']}" for c in named} - {f"stays:{c}" for c in opened}
    have = {w["id"] for w in ui if w["id"].startswith("stays:")}
    yield from (f"ui-words: {i} is {'missing' if i in want else 'the reason of no closed crew'}" for i in sorted(want ^ have))


def abilities(sheets: list[Sheet], rows: list[Record]) -> Iterator[str]:
    """What people can do names people there are and skills that a job in a mix has, each once in a row."""
    people = {p["person"] for s in sheets for p in s["people"]}
    skills = {c["skill"] for s in sheets for c in s["play"] if isinstance(c.get("skill"), str) and not isinstance(c.get("who"), dict)}
    for row in rows:
        listed = [*row["cant"], *row["slow"], *row["good"]]
        if row["person"] not in people:
            yield f"abilities: {row['person']} is nobody"
        yield from (f"abilities: {row['person']} has {i}, which no job in a mix has" for i in listed if i not in skills)
        if len(listed) != len(set(listed)):
            yield f"abilities: {row['person']} has a skill twice"
    first = [r["person"] for r in rows if "when" not in r]
    yield from (f"abilities: {p} has more than one row without a when" for p in sorted({p for p in first if first.count(p) > 1}))


def upsides(sheets: list[Sheet], ui: list[Record]) -> Iterator[str]:
    """Every card that takes something and is started from its tile says there what it is good for, in one short line. The opening has its own."""
    opens = ("setting", "passes", "lands", "at_once")
    want = {c["id"] for s in sheets if s.id != "i-0" for c in s["play"]
            if c.get("inputs") and c.get("kind") != "standing" and not isinstance(c["who"], dict) and not any(c.get(k) for k in opens)}
    openings = {c["id"] for s in sheets if s.id == OPENING for c in s["play"]}
    rows = [w for w in ui if w["kind"] == "upside" and w["id"] not in openings]
    have = [w["id"] for w in rows]
    yield from (f"ui-words: the upside of {i} is {'missing' if i in want else 'for no card that has one'}" for i in sorted(want ^ set(have)))
    yield from (f"ui-words: {i} has more than one upside" for i in sorted({i for i in have if have.count(i) > 1}))
    yield from (f"ui-words: the upside of {w['id']} is over {TILE} characters" for w in rows if len(w["text"]) > TILE)


def claims(sheets: list[Sheet], ui: list[Record]) -> Iterator[str]:
    """What the day bar calls each claim on a day is there, and no word is left over."""
    want, have = {r["claim_as"] for s in sheets for r in s["rates"] if "claim_as" in r}, {w["id"] for w in ui if w["kind"] == "claim"}
    yield from (f"ui-words: {i} is {'missing' if i in want else 'the name of no claim'}" for i in sorted(want ^ have))


def _sounds(sheet: Sheet) -> Iterator[str]:
    yield from (f"screen {s['id']}: a caption goes on a sound that plays, in words" for s in sheet["screen"]
                if "caption" in s and ("sound" not in s or s.get("plays") not in ("once", "bed") or not _said(s["caption"])))
    yield from (f"screen {s['id']}: a sound can't play as {s.get('plays')}" for s in sheet["screen"] if "sound" in s and s.get("plays") not in PLAYS)
    yield from (f"screen {s['id']}: an hour is day or night, and goes on a sound" for s in sheet["screen"]
                if "hour" in s and (s["hour"] not in ("day", "night") or not ("sound" in s or "same_as" in s)))


def _named(sheet: Sheet) -> Iterator[str]:
    """A rate that waits after another's hours or after a card, and an answer whose cost a rate takes, each name one of their own sheet. A hurt names who has it."""
    own, flags = {r["id"] for r in sheet["rates"]}, {s["id"] for s in sheet["states"] if s["kind"] == "flag"}
    cards = {c["id"] for c in sheet["play"]}
    yield from (f"rate {r['id']}: a hurt is of a person, not of the flag {r['acts']['of']}" for r in sheet["rates"] if "hurt" in r and r["acts"]["of"] in flags)
    yield from (f"rate {r['id']}: it can't pay after {r['after']}" for r in sheet["rates"] if "after" in r and not ((r["after"]["card"] in cards if "card" in r["after"] else r["after"].get("rate") in own) and r["after"]["days"] > 0))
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


def _acts(sheet: Sheet, words: dict[str, set[str | None]], rates: set[str]) -> Iterator[str]:
    paid: list[tuple[str, list[Record]]] = [(f"card {c['id']}", c.get("pays") or list[Record]()) for c in sheet["play"]]
    pays = [(name, p) for name, entries in paid for p in entries]
    for name, record in [*((f"rate {r['id']}", r) for r in sheet["rates"]), *pays]:
        acts: Record = record.get("acts") or Record()
        for key in ("on", "op", "of", "per", "scope", "for", "in"):
            if (key == "on" or key in acts) and acts.get(key) not in words[key] | OPEN.get(key, set()):
                yield f"{name}: {key} {acts.get(key)} isn't in the vocabulary"
        yield from (f"{name}: takes over {r}, which isn't an earlier rate" for r in record.get("takes_over", list[str]()) if r not in rates)
        yield from (f"{name}: no rate called {r} for its load" for r in record.get("load", dict[str, str]()).values() if r not in rates)
        if record.get("amount") is None:
            yield f"{name}: no amount"
