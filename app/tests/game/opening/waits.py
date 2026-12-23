"""Why a recorded row of the first 512 seconds isn't held to the new engine yet: by the row's kind and id, what it waits for."""
from typing import Any

NEEDS = "the needs (F1e)"
CAMP = "a camp store and what fills it (F1d's part of owed.jsonl)"
FIRST_BAR = "a fact for the first bar of a line of the mix, which has no `done:`"
PAGE = "what a page shows, and when (F1h)"

WAITS: dict[tuple[str, str], str] = {
    **{("trigger", i): NEEDS for i in ("t_hungry", "t_first_roots", "t_tired", "t_settled", "t_cook", "t_evening", "t_night", "t_screen_open")},
    **{("line", i): NEEDS for i in ("l_hungry", "l_roots", "l_tired", "l_roast", "l_settled")},
    **{("done", i): NEEDS for i in ("forage", "roast_roots", "rest")}, ("beat", "H1"): NEEDS,
    **{("opens", i): NEEDS for i in ("forage", "roast_roots", "roots", "rest", "cook_roots", "screen_fire", "weave_wattle", "tinder_fungus", "wattle", "wire")},
    **{(kind, i): CAMP for kind, i in (("trigger", "camp_1"), ("line", "l_camp_1"), ("trigger", "camp_2"), ("line", "l_camp_2"), ("opens", "camp"))},
    **{("done", i): FIRST_BAR for i in ("gather_wood", "scavenge", "woodcutting")},
    ("trigger", "t_stack"): FIRST_BAR, ("line", "l_stack"): FIRST_BAR,
    **{("opens", i): PAGE for i in ("nails", "flint")},
}


def waits(r: dict[str, Any]) -> str | None:
    if r["kind"] == "chip" or r["kind"] == "opens" and r["what"] in ("action", "chip"):
        return NEEDS
    if r["kind"] == "opens" and r["what"] in ("feature", "skill", "retired"):
        return PAGE
    return WAITS.get((r["kind"], r["id"]))
