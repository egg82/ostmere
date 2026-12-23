"""Why a recorded row of the first 512 seconds isn't held to the new engine yet: by the row's kind and id, what it waits for."""
from typing import Any

MIXED = "a share of the mix that starts a card, as main's does"
UNTRACED = "nothing in the new play goes by this id, and why isn't known yet"
FASTER = "work a tenth faster at some levels only (F1e)"
FIRST_BAR = "a fact for the first bar of a line of the mix, which has no `done:`"
PAGE = "what a page shows, and when (F1h)"

WAITS: dict[tuple[str, str], str] = {
    ("done", "rest"): MIXED, ("beat", "H1"): UNTRACED,
    **{("trigger", i): UNTRACED for i in ("t_cook", "t_evening", "t_night", "t_screen_open")},
    **{("opens", i): UNTRACED for i in ("tinder_fungus", "wire")},
    ("trigger", "camp_2"): FASTER, ("line", "l_camp_2"): FASTER,
    **{("done", i): FIRST_BAR for i in ("gather_wood", "scavenge", "woodcutting", "forage")},
    ("trigger", "t_stack"): FIRST_BAR, ("line", "l_stack"): FIRST_BAR,
    **{("opens", i): PAGE for i in ("nails", "flint", "camp")},
}


def waits(r: dict[str, Any]) -> str | None:
    if r["kind"] == "chip" and r["id"] == "tired" and not r["on"]:
        return MIXED
    if r["kind"] == "opens" and r["what"] in ("action", "chip", "feature", "skill", "retired"):
        return PAGE
    return WAITS.get((r["kind"], r["id"]))
