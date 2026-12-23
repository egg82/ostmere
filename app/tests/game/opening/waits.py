"""Why a recorded row of the first 512 seconds isn't held to the new engine yet: by the row's kind and id, what it waits for."""
from typing import Any

RULES = "a rule of the player's that taps, and a mix that starts a card (F1j)"
FASTER = "work a tenth faster at some levels only (F1e)"
FIRST_BAR = "a fact for the first bar of a line of the mix, which has no `done:`"
PAGE = "what a page shows, and when (F1h)"

WAITS: dict[tuple[str, str], str] = {
    **{("trigger", i): RULES for i in ("t_first_roots", "t_settled", "t_cook", "t_evening", "t_night", "t_screen_open")},
    **{("line", i): RULES for i in ("l_roots", "l_roast", "l_settled")},
    **{("done", i): RULES for i in ("forage", "roast_roots", "rest")}, ("beat", "H1"): RULES,
    **{("opens", i): RULES for i in ("cook_roots", "screen_fire", "weave_wattle", "tinder_fungus", "wattle", "wire")},
    ("trigger", "camp_2"): FASTER, ("line", "l_camp_2"): FASTER,
    **{("done", i): FIRST_BAR for i in ("gather_wood", "scavenge", "woodcutting")},
    ("trigger", "t_stack"): FIRST_BAR, ("line", "l_stack"): FIRST_BAR,
    **{("opens", i): PAGE for i in ("nails", "flint", "camp")},
}


def waits(r: dict[str, Any]) -> str | None:
    if r["kind"] == "chip" and r["id"] != "cold" and not r["on"]:
        return RULES
    if r["kind"] == "opens" and r["what"] in ("action", "chip", "feature", "skill", "retired"):
        return PAGE
    return WAITS.get((r["kind"], r["id"]))
