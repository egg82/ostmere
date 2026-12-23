"""One save kept from each released format, `kept/<n>.json`, beside the shape its types had, `kept/<n>.shape.txt` (EN76).

    python -m tests.game.kept_saves --write      # from app/, once for each new format

It writes the files of today's format and never touches one that is there: a released format doesn't change."""
import json
import sys
from collections.abc import Mapping
from pathlib import Path

from ashfall_app.game.codec import Json
from ashfall_app.game.save import decode, encode, save_codec
from ashfall_app.game.versions import RELEASED, SAVE_FORMAT, Step
from tests.game.late_save import late_save

KEPT = Path(__file__).parent / "kept"
MOST = 8
"""Entries kept of each long list."""
LONG = 40
"""Names in an object that is a list of things and not a record."""
type Leaves = dict[tuple[str, ...], Json]


def shape_now() -> str:
    return "".join(f"{at or '.'} {word}\n" for at, word in save_codec().shape)


def trimmed(value: Json) -> Json:
    if isinstance(value, list):
        return [trimmed(v) for v in value[:MOST]]
    if isinstance(value, dict):
        return {k: trimmed(v) for k, v in list(value.items())[:MOST if len(value) > LONG else LONG]}
    return value


def leaves(value: Json, at: tuple[str, ...] = ()) -> Leaves:
    """Every value by its place. An empty list or object is one, so that one that vanishes is seen."""
    rows = [(str(i), v) for i, v in enumerate(value)] if isinstance(value, list) else [*value.items()] if isinstance(value, dict) else []
    if not rows:
        return {at: value}
    return {place: leaf for key, part in rows for place, leaf in leaves(part, (*at, key)).items()}


def covered(place: tuple[str, ...], touches: tuple[str, ...]) -> bool:
    return any(len(steps) <= len(place) and all(s in ("*", p) for s, p in zip(steps, place, strict=False))
               for steps in (t.split(".") for t in touches))


def lost(old: Json, new: Json, touches: tuple[str, ...]) -> list[str]:
    """Every place where the new document differs from the old and no step said it would."""
    was, now = leaves(old), leaves(new)
    gone = object()
    return [".".join(p) for p in sorted(was.keys() | now.keys())
            if p != ("format",) and not covered(p, touches) and repr(was.get(p, gone)) != repr(now.get(p, gone))]


def shape_problems(folder: Path, newest: int, shape: str) -> list[str]:
    """What is missing for a released format, and how today's types differ from the newest one's."""
    names = {f"{n}.{end}" for n in range(1, newest + 1) for end in ("json", "shape.txt")}
    out = [f"{name} is missing: python -m tests.game.kept_saves --write" for name in sorted(names) if not (folder / name).is_file()]
    kept = folder / f"{newest}.shape.txt"
    if kept.is_file():
        rows = sorted(set(kept.read_text(encoding="utf-8").splitlines()) ^ set(shape.splitlines()))
        out += [f"the save's types changed with no new step in game/versions.py: {row}" for row in rows]
    return out


def touched(steps: Mapping[int, Step], since: int) -> tuple[str, ...]:
    return tuple(t for n, step in steps.items() if n >= since for t in step.touches)


def write() -> None:
    if not RELEASED:
        raise SystemExit("nothing is kept before the release (game/versions.py, RELEASED)")
    text = json.dumps(trimmed(json.loads(encode(late_save()))), ensure_ascii=False, indent=1) + "\n"
    decode(text)
    KEPT.mkdir(exist_ok=True)
    for name, body in ((f"{SAVE_FORMAT}.json", text), (f"{SAVE_FORMAT}.shape.txt", shape_now())):
        with (KEPT / name).open("x", encoding="utf-8") as f:
            f.write(body)


if __name__ == "__main__":
    if sys.argv[1:] != ["--write"]:
        raise SystemExit(__doc__)
    write()
