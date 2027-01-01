"""files.jsonl: the file that shows each state which isn't one file of its own name. Written from the manifests of the build.

    python tools/scene/pieces/files.py OUT/manifest.json [...]   # of several, a later one's piece wins

The map's rows come last, from the sheets themselves (charts/build.py).

A state is one side of somebody (`sitting` is sitting_front.png) or a loop (`smoke` is smoke_1.png to smoke_8.png, and
smoke_still.png for whoever wants no movement).
"""
import json
import sys
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from charts import build as charts   # the path is set on the line above
from pieces import build, poses   # the path is set on the line above

SIDES = ("front", "right", "left", "back")
"""Which side is taken: nothing says yet which way somebody faces."""
SOLID = {("charcoal_clamp", "opened"): [80, 48], ("charcoal_clamp", "smoking"): [80, 48], ("deer_and_elk", "bulls_lying"): [224, 130],
         ("bedrolls", "floor_two_rows"): [164, 82]}
"""What a drawing takes that nobody can lie on or under, up from its foot: all of it, or the clamp without its smoke. A row has it
as `size` (game/town/lying.py)."""


def _order(name: str) -> tuple[int, str]:
    if poses.state_of(name) == name:
        return -1, name
    parts = name.split("_")
    return next((n for n, side in enumerate(SIDES) if side in parts[-2:]), len(SIDES)), name


def rows(made: Mapping[str, Collection[str]], people: Collection[str], uses: Mapping[str, str],
         burning: Mapping[str, Mapping[str, str]] = {}) -> list[dict[str, Any]]:
    """`made` is each piece's drawings by name, `uses` who is drawn as another piece, and `burning` each piece's
    `build.burning`: a row has `flames` where something burns."""
    out: list[dict[str, Any]] = []
    for piece, every in sorted({**made, **{who: made[whose] for who, whose in uses.items()}}.items()):
        flames = burning.get(uses.get(piece, piece), {})
        own = {n for n in flames.values() if n.endswith("_flames")}
        names = {n for n in every if n not in own}
        shown: dict[str, dict[str, Any]] = {state: {"file": state, **loop} for state, loop in build.loops(names).items()}
        if uses.get(piece, piece) in people:
            for name in sorted(names, key=_order):
                shown.setdefault(poses.state_of(name), {"file": name, "frames": None, "ms": None})
        if uses.get(piece, piece) not in people:
            for state in flames:
                shown.setdefault(state, {"file": state, "frames": None, "ms": None})
        sizes = {state: {"size": size} for (drawn, state), size in SOLID.items() if drawn == piece}
        for state in sizes:
            shown.setdefault(state, {"file": state, "frames": None, "ms": None})
        burns = {state: {"flames": flames[row["file"]]} for state, row in shown.items() if row["file"] in flames}
        out += [{"piece": piece, "state": state, **row, **burns.get(state, {}), **sizes.get(state, {})} for state, row in sorted(shown.items())
                if row["file"] != state or row["frames"] or state in burns or state in sizes]
    return out


def main(manifests: list[str]) -> int:
    pieces: dict[str, Any] = {}
    for name in manifests:
        pieces |= json.loads(Path(name).read_text())
    if not pieces:
        print("no manifest, nothing written", file=sys.stderr)
        return 1
    table = rows({p: list(m["states"]) for p, m in pieces.items()}, {p for p, m in pieces.items() if m["kind"] == "person"},
                 build.todays()["uses"], {p: m["flames"] for p, m in pieces.items()})
    table += charts.rows()
    (HERE / "files.jsonl").write_text("".join(json.dumps(row) + "\n" for row in table))
    print(f"event=files_written pieces={len(pieces)} rows={len(table)} loops={sum(row['frames'] is not None for row in table)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
