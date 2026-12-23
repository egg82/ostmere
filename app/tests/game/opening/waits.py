"""Why a recorded row isn't held to the new engine yet: by the row's kind and id, what it waits for."""
from typing import Any

NO_SCENE = "the sheets give it no scene: what it opened waits for the card `evening` itself"
FIRST_BAR = "a fact for the first bar of a line of the mix, which has no `done:`"
PAGE = "what a page shows, and when (F1h)"
WALL = "a wall takes and pays at its bar's end, and main's second by second: right as it is (ruling 486)"
LEVEL_AND_IDLE = ("main's bar of forage is whole seconds and pays one item at any level, ours pays the hands' time (ruling 536); and main's mix stands "
                  "idle whole once a line of it is retired, where ours gives the share to its heir (format.md, `share_to`)")
HER_CUT = (f"{FIRST_BAR}; and its rule never holds then: a card here takes all it costs as it starts, right for every crew's card (rulings 530 and 546), "
           "and main's second by second, so the store the rule reads stays over its level (a rule that held would come 115 s early, as main's waits for the end of her bar)")
RETIRED_AT_ONCE = ("main lists a line in the instant that the scene which retires it lands, and a line that is retired is off the page here "
                   "(format.md, `retired_by`)")
PARTS = ("book", "mix", "ring", "ledger", "craft")
"""The features of main that are parts of the page. The others are drawn in the scene, or end a stretch of talk."""

WAITS: dict[tuple[str, str], str] = {
    **{("trigger", i): NO_SCENE for i in ("t_evening", "t_night", "t_screen_open")},
    **{("done", i): FIRST_BAR for i in ("gather_wood", "scavenge", "woodcutting", "forage", "weave_wattle", "n1_forage")},
    ("done", "n1_cut"): HER_CUT,
}
MISSES: dict[int, tuple[int | None, str]] = {
    **{n: (21, WALL) for n in (264, 266, 267)}, **{n: (-53, LEVEL_AND_IDLE) for n in (309, 310)},
    339: (None, RETIRED_AT_ONCE)}
"""Single rows of `base`, by number: how many seconds late each comes, fewer than none for one that comes early, None for one that never does, and why."""


def waits(r: dict[str, Any]) -> str | None:
    if r["kind"] == "opens" and (r["what"] in ("action", "chip", "retired") or r["what"] == "feature" and r["id"] not in PARTS):
        return PAGE
    return MISSES[r["n"]][1] if r["n"] in MISSES and r["play"] == "base" else WAITS.get((r["kind"], r["id"]))
