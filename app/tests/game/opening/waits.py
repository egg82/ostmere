"""Why a recorded row of the first 512 seconds isn't held to the new engine yet: by the row's kind and id, what it waits for."""
from typing import Any

MIXED = "a share of the mix that starts a card, as main's does"
UNTRACED = "nothing in the new play goes by this id, and why isn't known yet"
FIRST_BAR = "a fact for the first bar of a line of the mix, which has no `done:`"
PAGE = "what a page shows, and when (F1h)"
PARTS = ("book", "mix", "ring", "ledger", "craft")
"""The features of main that are parts of the page. The others are drawn in the scene, or end a stretch of talk."""

WAITS: dict[tuple[str, str], str] = {
    ("done", "rest"): MIXED, ("beat", "H1"): UNTRACED,
    **{("trigger", i): UNTRACED for i in ("t_cook", "t_evening", "t_night", "t_screen_open")},
    **{("done", i): FIRST_BAR for i in ("gather_wood", "scavenge", "woodcutting", "forage")},
}


def waits(r: dict[str, Any]) -> str | None:
    if r["kind"] == "chip" and r["id"] == "tired" and not r["on"]:
        return MIXED
    if r["kind"] == "opens" and (r["what"] in ("action", "chip", "retired") or r["what"] == "feature" and r["id"] not in PARTS):
        return PAGE
    return WAITS.get((r["kind"], r["id"]))
