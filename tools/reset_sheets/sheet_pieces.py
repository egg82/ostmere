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
NAMED: dict[str, tuple[str, ...]] = {"owned": ("credit",), "made": ("how", "credit"), "drawn": ("how",)}


def problems(sheets: list[Sheet], root: Path) -> list[str]:
    rows = shared(root, "pieces")
    by_id, used = {r["id"]: r for r in rows}, set[str]()
    sounds: dict[str, Record] = {}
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
        out += [f"{sheet.id}: screen {s['id']}: {x}" for key, s in own.items() for x in (*_says(s), *_names(key, s, sounds))]
    whole = len(sheets) == len(list(root.glob("*/stretch.json")))
    return out + [f"piece {i}: no record wants it" for i in by_id if whole and i not in used]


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
