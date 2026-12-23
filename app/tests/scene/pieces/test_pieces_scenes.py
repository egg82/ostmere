"""tools/scene/pieces/scenes.jsonl says which state or loop of its piece each scene record shows by day and by night.
A state's name comes from the recipe or the function that makes it, so for names the pieces are made from blank
parts with the painting left out. Only the size of a stage is measured from the bought art."""
import json
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from ashfall_app.design import parse
from ashfall_app.design.compile.checks_names import atoms
from ashfall_app.design.conditions import Atom, Fact, Op
from tests.scene.pieces.blank import SCENE, build, drawings
from draw import kit   # tools/scene, on the path blank puts it on

SHEETS = build.ROOT / "content/reset/sheets"


UNNAMED = {"after-the-ending": 10, 
           
           "iv-3": 24, "iv-4":
           17, "iv-5": 8, "iv-6": 9, "iv-7": 13, "v-1": 11, "v-2": 17, "v-5": 6, "v-6": 8}
"""How many records of each stretch name no piece, in the sheet or in a row of their own. It only shrinks; none for a
stretch that isn't here."""


def records(sheets: Path = SHEETS) -> dict[str, dict[str, Any]]:
    """Every scene record, by stretch and id, in the sheets' order."""
    return {f"{f.parent.name}/{r['id']}": r for f in sorted(sheets.glob("*/scene.jsonl"))
            for r in map(json.loads, f.read_text().splitlines()) if "id" in r}


def asked(table: list[dict[str, Any]], every: Mapping[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The records that name a piece, and those whose own row says which (null where nothing is made yet)."""
    own = {r["record"]: r["piece"] for r in table if "piece" in r}
    return {k: {**r, "piece": r.get("piece") or own[k]} for k, r in every.items() if r.get("piece") or k in own}


def pieces(named: str | list[str] | None) -> list[str]:
    return named if isinstance(named, list) else [named] if named else []


def unnamed(table: list[dict[str, Any]], every: Mapping[str, dict[str, Any]]) -> dict[str, int]:
    return dict(Counter(k.partition("/")[0] for k in every if k not in asked(table, every)))


FILES = {Fact.STATE: "states", Fact.SEEN: "beats", Fact.WAITS: "beats", Fact.SIGN: "beats", Fact.DONE: "play",
         Fact.STAGE: "play", Fact.SENT: "play", Fact.PARTY: "play", Fact.DAYS: "days"}
"""The sheet that has each kind of name a condition here may read. `days` is no sheet: it counts from a beat, a question
(offers), a card or the start."""
type Names = Mapping[str, Mapping[str, tuple[str, ...]]]


def names(sheets: Path = SHEETS) -> Names:
    """Each sheet's ids, and the values a state is given."""
    found: dict[str, dict[str, tuple[str, ...]]] = {
        kind: {r["id"]: tuple(r.get("values", ())) for f in sheets.glob(f"*/{kind}*.jsonl")
               for r in map(json.loads, f.read_text().splitlines())} for kind in {*FILES.values(), "offers"} - {"days"}}
    return found | {"days": found["beats"] | found["offers"] | found["play"] | {"start": ()}}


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
    made = drawings(monkeypatch, {p for r in asked(rows(), records()).values() for p in pieces(r["piece"])})
    return {p: names | set(build.loops(names)) for p, names in made.items()}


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
    out += [f"no row: {k}" for k in records if k not in have]
    out += [f"two rows: {k}" for k, n in have.items() if n > 1]
    if list(dict.fromkeys(r["record"] for r in table if r["record"] in records)) != [k for k in records if k in have]:
        out.append("not in the sheets' order")
    for r in table:
        key, fit = r["record"], r["fit"]
        if key not in records:
            continue
        for side in ("day", "night"):
            named: str | list[str] = records[key]["piece"]
            if isinstance(named, list):
                if r[side] is not None and len(r[side]) != len(named):
                    out.append(f"{key}: not one state for each piece by {side}")
                out += [p for n, s in zip(named, r[side] or (), strict=False) for p in side_problems(key, s, states.get(n, set()), there)]
            else:
                out += side_problems(key, r[side], states.get(named, set()), there)
            if records[key][side] is None and r[side] is not None:
                out.append(f"{key}: the record draws nothing by {side}")
        if fit not in ("best", "near", "none") or (fit == "best") == bool(r["wants"]):
            out.append(f"{key}: wants does not go with {fit}")
        if fit == "none" and (r["day"], r["night"]) != (None, None):
            out.append(f"{key}: none, and yet something is shown")
    return sorted(out)


def test_every_scene_record_with_a_piece_has_one_row_naming_what_is_made(states: dict[str, set[str]]):
    there = asked(rows(), records())
    assert len(states) > 200 and len(there) > 500
    assert scene_problems(rows(), there, states, names()) == []


def test_a_record_whose_sheet_names_no_piece_is_named_in_its_row_stretch_by_stretch():
    assert unnamed(rows(), records()) == UNNAMED


def test_a_row_names_the_piece_of_a_record_that_has_none():
    every = {"i-1/a": {"id": "a"}, "i-1/b": {"id": "b", "piece": "pail"}, "i-2/c": {"id": "c"}}
    row = {"record": "i-1/a", "piece": "hearth"}
    assert unnamed([], every) == {"i-1": 1, "i-2": 1}
    assert unnamed([row], every) == {"i-2": 1}
    assert {k: r["piece"] for k, r in asked([row], every).items()} == {"i-1/a": "hearth", "i-1/b": "pail"}


def footless(table: list[dict[str, Any]], today: Mapping[str, Any]) -> list[str]:
    """A drawing cut from today's scene says where its own foot is, or null where the sheet has moved the thing. Another's row has a
    foot only where the spot's ground isn't the place for it, and never null."""
    return [r["record"] for r in table if ("foot" not in r if r.get("piece") in today else "foot" in r and not r["foot"])]


def test_a_piece_from_todays_scene_says_where_it_stands():
    today = build.todays()["scene"]
    assert sum(r.get("piece") in today for r in rows()) >= 19 and footless(rows(), today) == []
    assert footless([{"record": "a", "piece": "x"}, {"record": "b", "piece": "y", "foot": None}, {"record": "c", "piece": "y", "foot": [1, 2]}], {"x": "prop"}) == ["a", "b"]


SLIDES: set[str] = set()
"""The staged records whose drawing still changes size, so slides sideways as it is built. It only shrinks."""


def staged(table: list[dict[str, Any]], every: Mapping[str, dict[str, Any]]) -> dict[str, tuple[str, list[str]]]:
    """The piece and states of every record whose states go by a stage or a count."""
    there = asked(table, every)
    out: dict[str, tuple[str, list[str]]] = {}
    for r in table:
        named: str | list[str] = there[r["record"]]["piece"]
        several: list[tuple[str, Any, Any]] = list(zip(named, r["day"], r["night"], strict=True)) if isinstance(named, list) else [(named, r["day"], r["night"])]
        for piece, *sides in several:
            cases: list[dict[str, Any]] = [c for side in sides if not isinstance(side, str) for c in side or ()]
            if any("stage:" in c["when"] or "laid_" in c["when"] for c in cases):
                states: list[str] = [c["state"] for c in cases if c["state"]] + [s for s in sides if isinstance(s, str)]
                states += [b["flames"] for b in r.get("burns", ())] + [*r.get("unlit", {}).values()]
                key = f"{r['record']} {piece}" if isinstance(named, list) else r["record"]
                out[key] = (piece, list(dict.fromkeys(states)))
    return out


@pytest.mark.skipif(not kit.TF.is_dir(), reason="a stage's size is the bought art's")
def test_every_stage_of_a_record_has_one_size_so_that_it_stands_still():
    want, table, book = staged(rows(), records()), {r["id"]: r for r in build.rows()}, build.recipes()
    done: dict[str, Any] = {}
    for piece in build.in_order(sorted({p for p, _ in want.values()}), book):
        done[piece] = build.make(table[piece], book, kit.TF, done)
    slides = {key for key, (piece, states) in want.items()
              if len({build.shown_as(table[piece], done[piece][s]).size for s in states}) > 1}
    assert len(want) > 30 and slides == SLIDES


def test_planted_faults_in_the_scenes_are_caught():
    there: Names = {"states": {"way": ("on", "off")}, "beats": {}, "play": {}, "days": {"b": ()}}
    record = {"piece": "a", "day": "a thing", "night": None}
    row: dict[str, Any] = {"record": "i-1/a", "day": "up", "night": None, "fit": "best", "wants": None}
    other = row | {"record": "i-1/b"}

    def found(*table: dict[str, Any], **records: Any) -> list[str]:
        return scene_problems(list(table), records or {"i-1/a": record}, {"a": {"up"}}, there)
    assert found(row) == []
    both = {"i-1/a": record | {"piece": ["a", "a"]}}
    assert found(row | {"day": ["up", "up"]}, **both) == []
    assert found(row | {"day": ["up"]}, **both) == ["i-1/a: not one state for each piece by day"]
    assert found() == ["no row: i-1/a"]
    assert found(row, row) == ["two rows: i-1/a"]
    assert found(row, other) == ["left over: i-1/b"]
    assert found(other, row, **{"i-1/a": record, "i-1/b": record}) == ["not in the sheets' order"]
    assert found(row | {"day": "gone"}) == ["i-1/a: gone is not made"]
    assert found(row | {"night": "up"}) == ["i-1/a: the record draws nothing by night"]
    assert found(row | {"fit": "near"}) == ["i-1/a: wants does not go with near"]
    assert found(row | {"fit": "none", "wants": "a thing"}) == ["i-1/a: none, and yet something is shown"]
    for when, said in (("no_such_state", "reads state:no_such_state, which isn't there"),
                       ("done:none", "reads done:none, which isn't there"),
                       ("days:none>=3", "reads days:none, which isn't there"),
                       ("way=up", "reads way=up, which it never is")):
        assert found(row | {"day": [{"when": when, "state": "up"}, {"when": "always", "state": None}]}) == [f"i-1/a: {said}"]
    assert found(row | {"day": [{"when": "days:b>=3", "state": "up"}, {"when": "always", "state": None}]}) == []
    assert found(row | {"day": [{"when": "way=on & away>=1", "state": "up"}, {"when": "always", "state": None}]}) == []
    assert found(row | {"day": [{"when": "a &", "state": "up"}, {"when": "always", "state": None}]}) == ["i-1/a: can't read a &"]
    assert found(row | {"day": [{"when": "way", "state": "up"}]}) == ["i-1/a: the last case does not always hold"]
