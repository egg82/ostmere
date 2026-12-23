"""tools/scene/pieces/scenes.jsonl says which state or loop of its piece each scene record shows by day and by night.
No bought art is read: a state's name comes from the recipe or the function that makes it, so the pieces are made
from blank parts with the painting left out."""
import json
import sys
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from ashfall_app.design import parse
from ashfall_app.design.compile.checks_names import atoms
from ashfall_app.design.conditions import Atom, Fact, Op

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from pieces import build, figures, recipe, things   # tools/scene, on the path from the line above

SHEETS = build.ROOT / "content/reset/sheets"

UNREAD = {"ii-4": 7, "ii-5": 17, "ii-6": 24, "ii-7": 15, "iii-1": 12, "iii-2": 14, "iii-3": 11, "iii-4": 16, "iii-5": 12,
          "iii-6": 11, "iii-7": 6, "iii-8": 5, "iii-9": 15, "iv-1": 12, "iv-2": 5, "iv-3": 10, "iv-4": 7, "iv-5": 8,
          "iv-6": 6, "iv-7": 9, "v-1": 11, "v-2": 12, "v-3": 13, "v-4": 9, "v-5": 18, "v-6": 14}
"""Scene records whose piece has several drawings that nobody has looked at yet, counted by stretch. It only shrinks."""


def asked(sheets: Path = SHEETS) -> dict[str, dict[str, Any]]:
    """Each scene record that names a piece, by stretch and id, in the sheets' order."""
    return {f"{f.parent.name}/{r['id']}": r for f in sorted(sheets.glob("*/scene.jsonl"))
            for r in map(json.loads, f.read_text().splitlines()) if r.get("piece")}


FILES = {Fact.STATE: "states", Fact.SEEN: "beats", Fact.WAITS: "beats", Fact.SIGN: "beats", Fact.DONE: "play",
         Fact.STAGE: "play", Fact.SENT: "play", Fact.PARTY: "play"}
"""The sheet that has each kind of name a condition here may read."""
type Names = Mapping[str, Mapping[str, tuple[str, ...]]]


def names(sheets: Path = SHEETS) -> Names:
    """Each sheet's ids, and the values a state is given."""
    return {kind: {r["id"]: tuple(r.get("values", ())) for f in sheets.glob(f"*/{kind}*.jsonl")
                   for r in map(json.loads, f.read_text().splitlines())} for kind in set(FILES.values())}


def wrong(atom: Atom, there: Names) -> str | None:
    """`away` and `just_back` are the game's own states (format.md)."""
    name = f"{atom.fact.value}:{atom.name}"
    if atom.fact is Fact.STATE and atom.name in ("away", "just_back"):
        return None
    if atom.fact not in FILES or atom.name not in there[FILES[atom.fact]]:
        return f"reads {name}, which isn't there"
    values = there[FILES[atom.fact]][atom.name]
    if atom.fact is Fact.STATE and values and atom.op in (Op.IS, Op.IS_NOT) and atom.against not in values:
        return f"reads {atom.name}={atom.against}, which it never is"
    return None


@pytest.fixture
def states(monkeypatch: pytest.MonkeyPatch) -> dict[str, set[str]]:
    """The states and loops the build makes for each piece a scene record names."""
    blank = Image.new("RGBA", (78, 144), (40, 60, 200, 255))
    held = things.Thing(Image.new("RGBA", (3, 9), "red"), (1, 4), "one")

    def cut(part: build.Row, packs: Path) -> Image.Image:
        _, _, width, height = part.get("box") or (0, 0, 256, 256)
        return Image.new("RGBA", (width, height), (40, 60, 200, 255))

    def painted(*asked: object) -> Image.Image:
        return blank

    def thing(name: str) -> things.Thing:
        return held

    def worn(who: figures.Figure, chain: str, *asked: object) -> figures.Figure:
        return who
    monkeypatch.setattr(build, "cut", cut)
    for name in ("layer", "stack", "drawing"):
        monkeypatch.setattr(recipe, name, painted)
    monkeypatch.setattr(figures, "thing", thing)
    monkeypatch.setattr(figures, "worn", worn)
    book, table = build.recipes(), {r["id"]: r for r in build.rows()}
    named = {r["piece"] for r in asked().values()} - set(build.not_made()["missing"])
    done: dict[str, Any] = {}
    for piece in build.in_order(sorted(named), book):
        done[piece] = build.make(table[piece], book, Path("no-packs"), done)
    out = {p: {n for n in done[p] if not n.startswith("_")} for p in named}
    return {p: names | set(build.loops(names)) for p, names in out.items()}


def rows() -> list[dict[str, Any]]:
    return [json.loads(line) for line in (SCENE / "pieces/scenes.jsonl").read_text().splitlines()]


def side_problems(key: str, shown: Any, states: set[str], there: Names) -> list[str]:
    """What is wrong with one `day` or `night`: a name, a list of cases read from the top, or nothing."""
    out: list[str] = []
    cases: list[dict[str, Any]] = [{"when": "always", "state": shown}] if shown is None or isinstance(shown, str) else shown
    for case in cases:
        if case["state"] is not None and case["state"] not in states:
            out.append(f"{key}: {case['state']} is not made")
        try:
            when = parse.parse(case["when"])
        except parse.BadCondition:
            out.append(f"{key}: can't read {case['when']}")
            continue
        out += [f"{key}: {p}" for a in atoms(when) if (p := wrong(a, there))]
    if cases[-1]["when"] != "always":
        out.append(f"{key}: the last case does not always hold")
    return out


def scene_problems(table: list[dict[str, Any]], records: Mapping[str, Mapping[str, Any]],
                   states: Mapping[str, set[str]], there: Names) -> list[str]:
    have = Counter(r["record"] for r in table)
    out = [f"left over: {k}" for k in have if k not in records]
    out += [f"two rows: {k}" for k, n in have.items() if n > 1]
    if list(dict.fromkeys(r["record"] for r in table if r["record"] in records)) != [k for k in records if k in have]:
        out.append("not in the sheets' order")
    for r in table:
        key, fit = r["record"], r["fit"]
        if key not in records:
            continue
        for side in ("day", "night"):
            out += side_problems(key, r[side], states.get(records[key]["piece"], set()), there)
            if records[key][side] is None and r[side] is not None:
                out.append(f"{key}: the record draws nothing by {side}")
        if fit not in ("best", "near", "none") or (fit == "best") == bool(r["wants"]):
            out.append(f"{key}: wants does not go with {fit}")
        if fit == "none" and (r["day"], r["night"]) != (None, None):
            out.append(f"{key}: none, and yet something is shown")
    return sorted(out)


def unread(table: list[dict[str, Any]], records: Mapping[str, Any]) -> dict[str, int]:
    have = {r["record"] for r in table}
    return dict(Counter(k.partition("/")[0] for k in records if k not in have))


def test_every_scene_record_with_a_piece_has_one_row_naming_what_is_made(states: dict[str, set[str]]):
    assert len(states) > 200 and len(asked()) > 500
    assert scene_problems(rows(), asked(), states, names()) == []


def test_the_records_without_a_row_are_those_held():
    assert unread(rows(), asked()) == UNREAD


def test_planted_faults_in_the_scenes_are_caught():
    there: Names = {"states": {"way": ("on", "off")}, "beats": {}, "play": {}}
    record = {"piece": "a", "day": "a thing", "night": None}
    row: dict[str, Any] = {"record": "i-1/a", "day": "up", "night": None, "fit": "best", "wants": None}
    other = row | {"record": "i-1/b"}

    def found(*table: dict[str, Any], **records: Any) -> list[str]:
        return scene_problems(list(table), records or {"i-1/a": record}, {"a": {"up"}}, there)
    assert found(row) == []
    assert unread([], {"i-1/a": record}) == {"i-1": 1}
    assert found(row, row) == ["two rows: i-1/a"]
    assert found(other) == ["left over: i-1/b"]
    assert found(other, row, **{"i-1/a": record, "i-1/b": record}) == ["not in the sheets' order"]
    assert found(row | {"day": "gone"}) == ["i-1/a: gone is not made"]
    assert found(row | {"night": "up"}) == ["i-1/a: the record draws nothing by night"]
    assert found(row | {"fit": "near"}) == ["i-1/a: wants does not go with near"]
    assert found(row | {"fit": "none", "wants": "a thing"}) == ["i-1/a: none, and yet something is shown"]
    for when, said in (("no_such_state", "reads state:no_such_state, which isn't there"),
                       ("done:none", "reads done:none, which isn't there"),
                       ("way=up", "reads way=up, which it never is")):
        assert found(row | {"day": [{"when": when, "state": "up"}, {"when": "always", "state": None}]}) == [f"i-1/a: {said}"]
    assert found(row | {"day": [{"when": "way=on & away>=1", "state": "up"}, {"when": "always", "state": None}]}) == []
    assert found(row | {"day": [{"when": "a &", "state": "up"}, {"when": "always", "state": None}]}) == ["i-1/a: can't read a &"]
    assert found(row | {"day": [{"when": "way", "state": "up"}]}) == ["i-1/a: the last case does not always hold"]
