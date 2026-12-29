"""The pieces' rows and the records that name them: each planted fault is found."""
from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest
import sheet_pieces as pieces
from sheet_model import Record, load, shared
from sheets import ROOT

SHEETS = load(ROOT)
AT = [s.id for s in SHEETS].index("i-1")
"""The stretch that the faults are planted in."""
ROWS = shared(ROOT, "pieces")
GONE: Record = {"id": "not_had_yet", "kind": "sound", "shows": "a hen", "from": "missing"}
"""Planted, because the sheets may have every piece they want."""


def found(monkeypatch: pytest.MonkeyPatch, rows: list[Record], records: dict[str, list[Record]] | None = None,
          presses: list[Record] | None = None) -> list[str]:
    at, sheets = SHEETS[AT], list(SHEETS)
    sheets[AT] = replace(at, records=at.records | {kind: at[kind] + more for kind, more in (records or {}).items()})

    def instead(root: Path, kind: str) -> list[Record]:
        return {"pieces": rows, "presses": presses}.get(kind) or shared(root, kind)
    monkeypatch.setattr(pieces, "shared", instead)
    return pieces.problems(sheets, ROOT)


def first(rows: list[Record], source: str) -> Record:
    return next(r for r in rows if r["from"] == source and "file" in r) if source in ("owned", "made") else next(r for r in rows if r["from"] == source)


def test_the_sheets_as_they_stand_have_none() -> None:
    assert ROWS
    assert pieces.problems(SHEETS, ROOT) == []


ROW_PLANTS: dict[str, tuple[str, Callable[[Record], object], str]] = {
    "from nowhere": ("owned", lambda r: r.update({"from": "bought"}), "from can't be 'bought'"),
    "made with no how": ("made", lambda r: r.pop("how"), "made, and no how"),
    "drawn with no how": ("drawn", lambda r: r.pop("how"), "drawn, and no how"),
    "no credit": ("owned", lambda r: r.pop("credit"), "owned, and no credit"),
    "no file": ("owned", lambda r: r.pop("file"), "owned, and no file"),
    "no pack": ("owned", lambda r: r.pop("pack"), "has no pack"),
    "no box": ("owned", lambda r: r.update(kind="prop", box=[]), "has no box"),
    "a path from home": ("owned", lambda r: r.update(file="~/x.png"), "~/x.png isn't a path inside a pack"),
    "missing with a file": ("missing", lambda r: r.update(file="x.png"), "missing, and it has a file"),
}


@pytest.mark.parametrize("plant", ROW_PLANTS)
def test_a_faulty_row_is_found(plant: str, monkeypatch: pytest.MonkeyPatch) -> None:
    source, spoil, says = ROW_PLANTS[plant]
    rows = copy.deepcopy([*ROWS, GONE])
    row = first(rows, source)
    spoil(row)
    assert any(x.startswith(f"piece {row['id']}: ") and says in x for x in found(monkeypatch, rows))


def test_a_row_declared_twice_or_wanted_by_none_is_found(monkeypatch: pytest.MonkeyPatch) -> None:
    spare = first(ROWS, "owned") | {"id": "spare"}
    assert found(monkeypatch, [*ROWS, ROWS[0], spare]) == [f"piece {ROWS[0]['id']} is declared 2 times", "piece spare: no record wants it"]


LAST = SHEETS[AT].id + "/x"
SOUND_PLANTS: dict[str, tuple[Record, str]] = {
    "nothing said": ({"plays": "once"}, "nothing says what plays: missing, a piece, same_as, a stop or a silence"),
    "missing and the same": ({"sound": "missing: a hen", "plays": "once", "same_as": "i-1/snd_howls"}, "it is a sound of its own and same_as"),
    "a piece and a stop": ({"piece": first(ROWS, "owned")["id"], "plays": "stop", "ends": ["i-1/snd_howls"]}, "it is a sound of its own and a stop"),
    "a stop with no ends": ({"plays": "stop"}, "a stop, and no ends"),
    "ends and no stop": ({"plays": "silence", "ends": ["i-1/snd_howls"]}, "it has ends, and isn't a stop"),
    "keeps and no silence": ({"plays": "once", "same_as": "i-1/snd_howls", "keeps": ["i-1/snd_glow"]}, "it keeps others, and isn't a silence with nothing of its own"),
    "the same as itself": ({"plays": "once", "same_as": LAST}, "its same_as is itself"),
    "a silence that keeps itself": ({"plays": "silence", "keeps": [LAST]}, "its keeps is itself"),
    "the same as a later one": ({"plays": "once", "same_as": "i-2/snd_fog"}, "its same_as i-2/snd_fog isn't a sound of this sheet or an earlier one"),
    "keeps what isn't there": ({"plays": "silence", "keeps": ["i-1/no_such"]}, "its keeps i-1/no_such isn't a sound of this sheet or an earlier one"),
    "ends what isn't there": ({"plays": "stop", "ends": ["i-1/no_such"]}, "its ends i-1/no_such isn't a sound of this sheet or an earlier one"),
    "the same at second hand": ({"plays": "once", "same_as": "i-1/y"}, "its same_as i-1/y is itself the same as another"),
}


@pytest.mark.parametrize("plant", SOUND_PLANTS)
def test_a_sound_that_does_not_say_one_way_what_plays_is_found(plant: str, monkeypatch: pytest.MonkeyPatch) -> None:
    record, says = SOUND_PLANTS[plant]
    copy_of_first: Record = {"id": "y", "sound": "a hen", "plays": "once", "same_as": "i-1/snd_howls"}
    assert found(monkeypatch, ROWS, {"screen": [copy_of_first, {"id": "x", "sound": "a hen"} | record]}) == [f"i-1: screen x: {says}"]


ON: Record = {"plays": "music", "on_line": "x.2"}
PLACED_PLANTS: dict[str, tuple[Record, list[str]]] = {
    "a sound one": (ON | {"far_line": "x.1", "off_line": {"line": "x.3", "how": "fade"}}, []),
    "far off and never near": ({"plays": "music", "far_line": "x.1"}, ["it has a far_line or an off_line, and no on_line"]),
    "no such line": (ON | {"on_line": ["x.2", "x.9"]}, ["no line here called x.9"]),
    "two scenes": (ON | {"far_line": "z.1"}, ["its lines are of more than one scene"]),
    "near before it is far": (ON | {"far_line": "x.3"}, ["it is far off no earlier than it is near"]),
    "over before it starts": (ON | {"off_line": {"line": "x.1", "how": "cut"}}, ["it ends no later than it starts"]),
    "an end of no kind": (ON | {"off_line": {"line": "x.3", "how": "slowly"}}, ["it can't end as slowly"]),
}


@pytest.mark.parametrize("plant", PLACED_PLANTS)
def test_a_sound_on_a_line_that_cannot_play_so_is_found(plant: str, monkeypatch: pytest.MonkeyPatch) -> None:
    record, says = PLACED_PLANTS[plant]
    lines: list[Record] = [{"id": f"{scene}.{n}", "in": scene, "seq": n} for scene in ("x", "z") for n in (1, 2, 3)]
    sound: Record = {"id": "x", "sound": "a hen", "same_as": "i-1/snd_howls"} | record
    assert found(monkeypatch, ROWS, {"lines": lines, "screen": [sound]}) == [f"i-1: screen x: {s}" for s in says]


def test_a_piece_held_back_for_a_line_plays_nowhere_else(monkeypatch: pytest.MonkeyPatch) -> None:
    held = next(i for s in SHEETS for r in s["screen"] if "on_line" in r and r["plays"] == "music" for i in [r["piece"]])
    loose: Record = {"id": "x", "sound": "a hen", "piece": held, "asset": held, "plays": "music"}
    assert found(monkeypatch, ROWS, {"screen": [loose]}) == [f"piece {held} is held back for a line, and other music plays it"]


HAD = first(ROWS, "owned")["id"]
RECORD_PLANTS: dict[str, tuple[str, Record, str]] = {
    "no such piece": ("scene", {"art": "a hen", "piece": "no_such"}, "no piece called no_such"),
    "missing and named": ("scene", {"art": "missing: a hen", "piece": HAD}, "its art is missing, and it names a piece"),
    "had and not": ("people", {"sprite": "a hen", "piece": [GONE["id"]]}, "nothing it names is had, and its sprite doesn't say missing"),
    "a picture picked by ear": ("scene", {"art": "a hen", "piece": HAD, "asset": HAD}, "only a sound has an asset"),
    "picked from elsewhere": ("screen", {"sound": "a hen", "piece": HAD, "asset": "other"}, "its asset other isn't one of its pieces"),
    "picked and missing": ("screen", {"sound": "a hen", "piece": [HAD, GONE["id"]], "asset": GONE["id"]}, f"its asset {GONE['id']} is missing"),
}


@pytest.mark.parametrize("plant", RECORD_PLANTS)
def test_a_record_at_odds_with_its_pieces_is_found(plant: str, monkeypatch: pytest.MonkeyPatch) -> None:
    kind, record, says = RECORD_PLANTS[plant]
    rows = [*ROWS, GONE] if GONE["id"] in record["piece"] else ROWS
    assert found(monkeypatch, rows, {kind: [{"id": "x"} | record]}) == [f"{SHEETS[AT].id}: {kind} x: {says}"]


PRESS_PLANTS: dict[str, tuple[Record, str]] = {
    "for no skill": ({"on": "skill:no_such"}, "presses: skill:no_such is no press, and no card's skill"),
    "there twice": ({"on": "press"}, "presses: press is there 2 times"),
    "no such piece": ({"piece": "no_such", "asset": "no_such"}, "presses: skill:mining: no piece called no_such"),
    "not picked": ({"asset": None}, "presses: skill:mining: it has no asset"),
}


@pytest.mark.parametrize("plant", PRESS_PLANTS)
def test_a_faulty_press_is_found(plant: str, monkeypatch: pytest.MonkeyPatch) -> None:
    change, says = PRESS_PLANTS[plant]
    rows = shared(ROOT, "presses")
    row = {k: v for k, v in (rows[0] | {"on": "skill:mining"} | change).items() if v is not None}
    assert found(monkeypatch, ROWS, presses=[*rows, row]) == [says]
