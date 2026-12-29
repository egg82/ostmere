"""Check the pieces of art and sound: every row can be cut or drawn again, every record's `piece` and `asset` agree with its words, and every sound says one way what plays."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from sheet_model import Record, Sheet, shared

WANTS = (("scene", "art"), ("people", "sprite"), ("screen", "sound"))
"""The files whose records name pieces, and the field that says in words what is wanted."""
FROM = ("owned", "made", "drawn", "missing")
MISSING = "missing: "
PRESSES = ("press", "refused", "done")
"""What a sound in `presses.jsonl` can be for, beside a card's skill."""
NAMED: dict[str, tuple[str, ...]] = {"owned": ("credit",), "made": ("how", "credit"), "drawn": ("how",)}


def problems(sheets: list[Sheet], root: Path) -> list[str]:
    rows = shared(root, "pieces")
    by_id, used = {r["id"]: r for r in rows}, set[str]()
    sounds: dict[str, Record] = {}
    placed, loose = set[str](), set[str]()
    out = [f"piece {i} is declared {n} times" for i, n in Counter(r["id"] for r in rows).items() if n > 1]
    out += [f"piece {r['id']}: {x}" for r in rows for x in _row(r)]
    for sheet in sheets:
        for kind, words in WANTS:
            for record in sheet[kind]:
                used |= set(_ids(record, "piece"))
                who = record.get("id") or record.get("person")
                out += [f"{sheet.id}: {kind} {who}: {x}" for x in _record(record, words, by_id)]
        own = {f"{sheet.id}/{s['id']}": s for s in sheet["screen"] if "sound" in s}
        sounds |= own
        out += [f"{sheet.id}: screen {s['id']}: {x}" for key, s in own.items() for x in (*_says(s), *_names(key, s, sounds), *_placed(s, sheet))]
        for s in own.values():
            if s.get("plays") == "music":
                (placed if "on_line" in s else loose).update(_ids(s, "piece"))
    out += [f"piece {i} is held back for a line, and other music plays it" for i in sorted(placed & loose)]
    whole = len(sheets) == len(list(root.glob("*/stretch.json")))
    presses = shared(root, "presses")
    used |= {i for r in presses for i in _ids(r, "piece")}
    out += [f"presses: {r['on']}: {x}" for r in presses for x in _record(r, "sound", by_id)]
    out += _presses(presses, {c["skill"] for s in sheets for c in s["play"] if isinstance(c["skill"], str)} if whole else None)
    return out + [f"piece {i}: no record wants it" for i in by_id if whole and i not in used]


def _presses(rows: list[Record], skills: set[str] | None) -> Iterator[str]:
    """Each is for one thing, once, and has its pick. `skills` are the cards', or None where not every sheet is read."""
    for on, n in Counter(r["on"] for r in rows).items():
        if n > 1:
            yield f"presses: {on} is there {n} times"
        kind, _, skill = on.partition(":")
        if on not in PRESSES and (kind != "skill" or skill in ("", "none") or (skills is not None and skill not in skills)):
            yield f"presses: {on} is no press, and no card's skill"
    yield from (f"presses: there is none for {on}" for on in PRESSES if on not in {r["on"] for r in rows})
    yield from (f"presses: {r['on']}: it has no {key}" for r in rows for key in ("piece", "asset", "sound", "why") if not r.get(key))


def _ids(record: Record, key: str) -> list[str]:
    ids: str | list[str] = record.get(key, [])
    return [ids] if isinstance(ids, str) else ids


def _row(row: Record) -> Iterator[str]:
    source, parts = row.get("from"), row.get("parts") or ([row] if "file" in row else [])
    if source not in FROM:
        yield f"from can't be {source!r}"
        return
    yield from (f"{source}, and no {key}" for key in NAMED.get(source, ()) if not row.get(key))
    if source in ("owned", "made") and not parts:
        yield f"{source}, and no file"
    if source == "missing" and parts:
        yield "missing, and it has a file"
    for part in parts:
        yield from (f"{part.get('file')} has no {key}" for key in ("pack", "file") if not part.get(key))
        if row["kind"] != "sound" and len(part.get("box", [])) != 4:
            yield f"{part.get('file')} has no box"
        yield from (f"{path} isn't a path inside a pack" for path in (part.get("pack") or "", part.get("file") or "") if path.startswith(("/", "~")))


def _record(record: Record, words: str, by_id: dict[str, Record]) -> Iterator[str]:
    pieces, picked = _ids(record, "piece"), _ids(record, "asset")
    unknown = [i for i in pieces if i not in by_id]
    yield from (f"no piece called {i}" for i in unknown)
    if MISSING in (record.get(words) or ""):
        if pieces:
            yield f"its {words} is missing, and it names a piece"
    elif pieces and not unknown and all(by_id[i]["from"] == "missing" for i in pieces):
        yield f"nothing it names is had, and its {words} doesn't say missing"
    if picked and words != "sound":
        yield "only a sound has an asset"
    yield from (f"its asset {i} isn't one of its pieces" for i in picked if i not in pieces)
    yield from (f"its asset {i} is missing" for i in picked if i in by_id and by_id[i]["from"] == "missing")


def _says(sound: Record) -> Iterator[str]:
    """What plays, said exactly one way: missing, a piece, same_as, a stop, or a silence with none of them."""
    plays, own = sound.get("plays"), MISSING in sound["sound"] or bool(_ids(sound, "piece"))
    ways = [way for way, said in (("a sound of its own", own), ("same_as", "same_as" in sound), ("a stop", plays == "stop")) if said]
    if len(ways) > 1:
        yield f"it is {' and '.join(ways)}"
    if not ways and plays != "silence":
        yield "nothing says what plays: missing, a piece, same_as, a stop or a silence"
    if (plays == "stop") != bool(sound.get("ends")):
        yield "a stop, and no ends" if plays == "stop" else "it has ends, and isn't a stop"
    if "keeps" in sound and (ways or plays != "silence"):
        yield "it keeps others, and isn't a silence with nothing of its own"


def _names(key: str, sound: Record, sounds: dict[str, Record]) -> Iterator[str]:
    """The other sounds it names. `sounds` holds this sheet's and the earlier ones'."""
    for field in ("same_as", "keeps", "ends"):
        for other in _ids(sound, field):
            if other == key:
                yield f"its {field} is itself"
            elif other not in sounds:
                yield f"its {field} {other} isn't a sound of this sheet or an earlier one"
            elif field == "same_as" and "same_as" in sounds[other]:
                yield f"its same_as {other} is itself the same as another"


def _placed(sound: Record, sheet: Sheet) -> Iterator[str]:
    """A sound that starts on a line: its lines are one scene's, far off before near, and its end after."""
    off: Record = sound.get("off_line", {})
    named = [*_ids(sound, "far_line")[:1], *_ids(sound, "on_line"), *_ids(off, "line")]
    if not named:
        return
    if "on_line" not in sound:
        yield "it has a far_line or an off_line, and no on_line"
        return
    if sound.get("plays") not in ("once", "bed", "music"):
        yield "a silence or a stop can't start on a line"
    if off and off.get("how") not in ("cut", "fade"):
        yield f"it can't end as {off.get('how')}"
    lines = {line["id"]: line for line in sheet["lines"]}
    unknown = [i for i in named if i not in lines]
    yield from (f"no line here called {i}" for i in unknown)
    if unknown:
        return
    if len({lines[i]["in"] for i in named}) > 1:
        yield "its lines are of more than one scene"
        return
    on = [lines[i]["seq"] for i in _ids(sound, "on_line")]
    if "far_line" in sound and lines[sound["far_line"]]["seq"] >= min(on):
        yield "it is far off no earlier than it is near"
    if off and lines[off["line"]]["seq"] <= max(on):
        yield "it ends no later than it starts"
