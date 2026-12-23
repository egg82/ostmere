"""Each recorded row beside the same thing in a play on the new engine."""
from typing import Any

from tests.game.opening.player import NEW_NAMES
from tests.game.opening.waits import waits

Row = dict[str, Any]
SKILL_BARS = {"scavenging": 12, "woodcutting": 8}
"""Seconds of a full bar on main at half of the hands, which is what brings a level: `work_s` 6 and 4."""
BARS = {"t_flint": 12, "l_flint": 12, "t_flint_2": 12, "l_flint_2": 12, "t_woodcutting_2": 8, "l_wc_2": 8, "t_first_wood": 5, "l_wood": 5, "t_nail": 6,
        "l_nail": 6, "t_wall": 45, "l_wall": 45, "t_stool_first": 6, "l_stool_first": 6}
"""The bar of the card that brings each scene."""


def key(r: Row) -> tuple[str, str, int]:
    kind = "scene" if r["kind"] in ("trigger", "beat") else r["kind"]
    return kind, str(NEW_NAMES.get(r["id"], r["id"])), r.get("n_done", r.get("stage", r.get("level", int(r.get("on", 0)))))


def compared(recorded: tuple[Row, ...], seen: list[Row], to: int) -> list[Row]:
    """`off` is played less recorded; None where the play has no such thing. `bar` is main's, of the card that brings the row."""
    played = {key(r): r["at"] for r in reversed(seen)}
    works = {r["id"]: r["wants"]["work_s"] for r in recorded if r["kind"] == "done" and "work_s" in r.get("wants", {})}
    out, last = list[Row](), 0
    for r in recorded:
        if r["at"] > to or r["kind"] == "act":
            continue
        if r["kind"] == "done":
            last = works[r["id"]]
        at = played.get(key(r))
        bar = SKILL_BARS.get(r["id"]) if r["kind"] == "level" else BARS.get(r["id"]) or works.get(r["id"]) or works.get(r.get("card", "")) or last
        out.append({"n": r["n"], "at": r["at"], "kind": r["kind"], "id": r["id"], "played": at, "off": None if at is None else at - r["at"],
                    "bar": bar, "waits": waits(r)})
    return out
