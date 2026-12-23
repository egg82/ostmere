"""Each recorded row beside the same thing in a play on the new engine."""
from collections import Counter
from typing import Any

from tests.design.opening.opening_sheets import NEW_NAMES
from tests.game.opening.waits import waits

Row = dict[str, Any]
SKILL_CARDS = {"scavenging": ("scavenge", 6), "woodcutting": ("woodcutting", 4)}
"""The card whose bar brings a level, and its `work_s` on main. The bar takes as much longer as the mix that runs gives it less than all of
the hands."""
STEPS = {"A11": ("done", "sit_up"), "A12": ("done", "look_out"), "H2": ("scene", "t_morning"), "H3": ("done", "look_out"), "A13": ("done", "set_snare"),
         "H4": ("done", "set_snare"), "A14": ("done", "look_over_camp"), "H5": ("done", "look_over_camp"), "P0.1": ("done", "build_lean_to"),
         "P0.2": ("done", "build_larder"), "P0.3": ("done", "build_smoke_rack"), "H6": ("scene", "t_first_smoke"), "H7": ("scene", "t_prints"),
         "P0.4": ("done", "take_stock"), "B3": ("done", "take_stock"), "A15": ("done", "give_stool"), "J1": ("done", "give_stool"),
         "J2": ("scene", "t_night_2"), "J3": ("scene", "t_morning_3"), "A16": ("done", "make_room"), "J4": ("done", "make_room"),
         "A17": ("done", "build_shelter")}
"""What each `beat` row is the name of: main's own table has its card's first finish, or its trigger (tests/dayone/player/beats.py and
tests/daytwo/play/content.py on main). H1 has a scene of its own here."""
BARS = {"t_flint": 12, "l_flint": 12, "t_flint_2": 12, "l_flint_2": 12, "t_woodcutting_2": 8, "l_wc_2": 8, "t_first_wood": 5, "l_wood": 5, "t_nail": 6,
        "l_nail": 6, "t_wall": 45, "l_wall": 45, "t_stool_first": 6, "l_stool_first": 6}
"""The bar of the card that brings each scene."""


def key(r: Row) -> tuple[str, str, int]:
    kind = "scene" if r["kind"] in ("trigger", "beat") else r["kind"]
    return kind, str(NEW_NAMES.get(r["id"], r["id"])), r.get("n_done", r.get("stage", r.get("level", int(r.get("on", 0)))))


def skill_of(r: Row) -> str | None:
    """The skill whose level this row is, or waits for."""
    when = r.get("wants", {}).get("when", {})
    return r["id"] if r["kind"] == "level" else when["id"] if when.get("subject_kind") == "skill_level" else None


def bar_of(skill: str, shares: dict[str, int]) -> float | None:
    if skill not in SKILL_CARDS:
        return None
    card, work = SKILL_CARDS[skill]
    return work * 10_000 / shares.get(card, 10_000)


def compared(recorded: tuple[Row, ...], seen: list[Row], to: int) -> list[Row]:
    """`off` is played less recorded; None where the play has no such thing. `bar` is main's, of the card that brings the row. A
    chip comes and goes many times: each is held to the one with its number."""
    played = dict[tuple[str, str, int], list[int]]()
    for r in seen:
        played.setdefault(key(r), []).append(r["at"])
    works = {r["id"]: r["wants"]["work_s"] for r in recorded if r["kind"] == "done" and "work_s" in r.get("wants", {})}
    out, last = list[Row](), 0
    mixes, runs = dict[str, dict[str, int]](), ""
    chips = Counter[tuple[str, str, int]]()
    for r in recorded:
        if r["at"] > to:
            continue
        if r["kind"] == "act":
            mixes |= {r["id"]: r["shares"]} if r["do"] == "save_mix" else {}
            runs = r["id"] if r["do"] == "switch_mix" else runs
            continue
        if r["kind"] == "done":
            last = works[r["id"]]
        kind, step, n = (*STEPS[r["id"]], int(STEPS[r["id"]][0] == "done")) if r["kind"] == "beat" and r["id"] in STEPS else key(r)
        times = played.get((kind, step, n), ())[chips[kind, step, n]:]
        chips[kind, step, n] += kind == "chip"
        at = times[0] if times else None
        skill = skill_of(r)
        bar = skill and bar_of(skill, mixes.get(runs, {})) or BARS.get(r["id"]) or works.get(step) or works.get(r.get("card", "")) or last
        out.append({"n": r["n"], "at": r["at"], "kind": r["kind"], "id": r["id"], "played": at, "off": None if at is None else at - r["at"],
                    "bar": bar, "waits": waits(r)})
    return out
