"""The one folder the page asks for drawings in, from the builds' own. Whoever deploys runs it on the assets volume.

    python tools/scene/pieces/art_folder.py ASSETS DRAWINGS OUT [OUT ...]

Writes ASSETS/art/pieces/<piece>/<file>.png from each OUT of build.py, a later one winning the whole piece, and
ASSETS/art/drawings from DRAWINGS. A piece that no OUT has is left as it is. Exits 1 with the name of every file that the
tables beside this ask for and nobody made.
"""
import json
import shutil
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pieces import build   # the path is set on the line above

type Asked = set[tuple[str, str]]


def table(name: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in (HERE / name).read_text().splitlines()]


def lay_out(assets: Path, builds: Sequence[Path], drawings: Path, uses: Mapping[str, str]) -> int:
    """How many pieces were written."""
    whose = {piece: out / piece for out in builds for piece in json.loads((out / "manifest.json").read_text())}
    whose |= {who: whose[piece] for who, piece in uses.items() if piece in whose}
    for piece, folder in whose.items():
        to = assets / "art/pieces" / piece
        if to.exists():
            shutil.rmtree(to)
        shutil.copytree(folder, to)
    shutil.copytree(drawings, assets / "art/drawings", dirs_exist_ok=True)
    return len(whose)


def _named(said: str | list[dict[str, str]] | None) -> list[str]:
    """The states of one drawing by day or by night: a word, or the state of each case."""
    return [said] if isinstance(said, str) else [case["state"] for case in said or () if case["state"]]


def asked() -> Asked:
    """Every piece and state that the tables of poses and of things name."""
    piece_of = {f"{f.parent.name}/{r['id']}": r.get("piece") for f in (build.ROOT / "content/reset/sheets").glob("*/scene.jsonl")
                for r in map(json.loads, f.read_text().splitlines())}
    out: Asked = {(r["person"], r["state"]) for r in table("poses.jsonl") if r["state"]}
    for row in table("scenes.jsonl"):
        for side in (row["day"], row["night"], row.get("morning")):
            piece: str | list[str] = row.get("piece") or piece_of[row["record"]]
            if isinstance(piece, list):   # a list of pieces has a list of states, one each
                out |= {(p, state) for p, said in zip(piece, side or (), strict=False) for state in _named(said)}
                continue
            states = _named(side)
            out |= {(str(piece), state) for state in (*states, *row.get("unlit", {}).values()) if state}
    return out


def missing(pieces: Path, wanted: Asked, files: Iterable[Mapping[str, Any]]) -> list[str]:
    rows = {(r["piece"], r["state"]): r for r in files}
    out: list[str] = []
    for piece, state in sorted(wanted):
        row = rows.get((piece, state), {"file": state, "frames": None})
        ends = [f"_{n + 1}" for n in range(row["frames"])] + ["_still"] if row["frames"] else [""]
        out += [name for shown in (row["file"], row.get("flames")) if shown for end in ends if not (pieces / (name := f"{piece}/{shown}{end}.png")).exists()]
    return out


def main(assets: str, drawings: str, *builds: str) -> int:
    count = lay_out(Path(assets), [Path(b) for b in builds], Path(drawings), build.todays()["uses"])
    wanted = asked()
    lost = missing(Path(assets) / "art/pieces", wanted, table("files.jsonl"))
    print(*lost, f"event=art_laid_out pieces={count} asked={len(wanted)} missing={len(lost)}", sep="\n")
    return 1 if lost or not count else 0


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
