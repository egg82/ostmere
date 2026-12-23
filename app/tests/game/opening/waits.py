"""Why a recorded row isn't held to the new engine yet: by the row's kind and id, what it waits for."""
from typing import Any

NO_SCENE = "the sheets give it no scene: what it opened waits for the card `evening` itself"
FIRST_BAR = "a fact for the first bar of a line of the mix, which has no `done:`"
PAGE = "what a page shows, and when (F1h)"
WALL = "a wall takes and pays at its bar's end, and main's second by second: right as it is (ruling 486)"
FULLNESS = "fullness is 0.015 over main's from the finish of row 147 on, and the chip needs it at 3 a second before the pot is tapped"
ROOTS = "roots are 0.1 over main's from its forage at 2382 on, so the rule that forages comes on later"
PARTS = ("book", "mix", "ring", "ledger", "craft")
"""The features of main that are parts of the page. The others are drawn in the scene, or end a stretch of talk."""

WAITS: dict[tuple[str, str], str] = {
    **{("trigger", i): NO_SCENE for i in ("t_evening", "t_night", "t_screen_open")},
    **{("done", i): FIRST_BAR for i in ("gather_wood", "scavenge", "woodcutting", "forage", "weave_wattle")},
}
MISSES: dict[int, tuple[int | None, str]] = {
    **{n: (None, FULLNESS) for n in (255, 258)}, **{n: (14, ROOTS) for n in (260, 261, 262)}, **{n: (21, WALL) for n in (264, 266, 267)},
}
"""Single rows of `base`, by number: how many seconds late each comes, None for one that never does, and why."""


def waits(r: dict[str, Any]) -> str | None:
    if r["kind"] == "opens" and (r["what"] in ("action", "chip", "retired") or r["what"] == "feature" and r["id"] not in PARTS):
        return PAGE
    return MISSES[r["n"]][1] if r["n"] in MISSES and r["play"] == "base" else WAITS.get((r["kind"], r["id"]))
