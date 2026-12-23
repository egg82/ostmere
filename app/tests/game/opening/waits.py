"""Why a recorded row isn't held to the new engine yet: by the row's kind and id, what it waits for."""
from typing import Any

NO_SCENE = "the sheets give it no scene: what it opened waits for the card `evening` itself"
FIRST_BAR = "a fact for the first bar of a line of the mix, which has no `done:`"
PAGE = "what a page shows, and when (F1h)"
CAMP = "the camp filled by the hands at their share of the mix (F1td)"
WHOLE_BAR = """a rule that taps a line stops at its level here, and on main once the bar it is in is full (`economy/hands`, F1zd): `forage` from 421
has 31 s of the hands for main's 35"""
PARTS = ("book", "mix", "ring", "ledger", "craft")
"""The features of main that are parts of the page. The others are drawn in the scene, or end a stretch of talk."""

WAITS: dict[tuple[str, str], str] = {
    **{("trigger", i): NO_SCENE for i in ("t_evening", "t_night", "t_screen_open")},
    **{("done", i): FIRST_BAR for i in ("gather_wood", "scavenge", "woodcutting", "forage", "weave_wattle")},
    ("trigger", "camp_3"): CAMP, ("line", "l_camp_3"): CAMP,
    ("trigger", "t_tinder"): WHOLE_BAR, ("line", "l_tinder"): WHOLE_BAR, ("level", "foraging"): WHOLE_BAR,
}


def waits(r: dict[str, Any]) -> str | None:
    if r["kind"] == "opens" and (r["what"] in ("action", "chip", "retired") or r["what"] == "feature" and r["id"] not in PARTS):
        return PAGE
    return WAITS.get((r["kind"], r["id"]))
