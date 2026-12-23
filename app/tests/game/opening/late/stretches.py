"""Short stretches of the recorded opening that lie past the part that is played whole. Each starts from a save the play itself came to,
in `late.jsonl`. `PYTHONPATH=.:../tools/reset_sheets python -m tests.game.opening.late.stretches`, from app/, plays `base` through and
writes them again: about three minutes. Do so when a change moves the play before one of them, or changes what a save holds."""
import json
from pathlib import Path

from ashfall_app.engine.core.ids import MixId
from ashfall_app.game.save import decode, encode
from tests.game.opening import plays
from tests.game.opening.compare import Row, compared
from tests.game.opening.player import Player, begun, catalogue, stops

FILE = Path(__file__).with_name("late.jsonl")
STRETCHES = ((9200, 9410), (14480, 14500), (14900, 15120), (19450, 19625))
"""From the second of a kept save, at which no tap has the hands, to the last second that is played."""


def acts(after: int, to: int) -> list[Row]:
    return [r for r in plays.rows("base") if r["kind"] == "act" and after < r["at"] <= to]


def played(start: int, to: int) -> list[Row]:
    """Every row recorded in the stretch, beside its like in the play."""
    (kept,) = (r for r in map(json.loads, FILE.read_text(encoding="utf-8").splitlines()) if r["at"] == start)
    player = Player(catalogue()[0], decode(json.dumps(kept["save"])), mix=MixId(kept["mix"]))
    stops(player, iter(acts(start, to)), to)
    bars = {r["n"]: r["bar"] for r in compared(plays.rows("base"), [], to)}
    return [r | {"bar": bars[r["n"]]} for r in compared(tuple(r for r in plays.rows("base") if r["at"] > start), player.seen, to)]


def keep() -> None:
    player, at, out = begun(catalogue()[0]), -1, list[str]()
    for start, _ in STRETCHES:
        stops(player, iter(acts(at, start)), start)
        if player.tap or player.short or player.mix is None:
            raise ValueError(f"a tap waits or has the hands at {start}")
        at = start
        out.append(json.dumps({"at": start, "mix": player.mix, "save": json.loads(encode(player.save))}, separators=(",", ":")) + "\n")
    FILE.write_text("".join(out), encoding="utf-8")


if __name__ == "__main__":
    keep()
