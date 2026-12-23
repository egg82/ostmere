"""The amounts that set a state (thresholds.jsonl)."""
from collections.abc import Mapping

from ..ids import StateId
from ..parts.levels import Level, Measures
from ..targets import exact
from .source import Json, Source

KINDS = {Measures.STORE: "store", Measures.SKILL: "skill", Measures.PRACTICE: "skill"}
"""What the sheets call the thing measured, for those that a target can name."""
SETS = {"at_most": True, "at_least": False}


def levels_of(src: Source) -> Mapping[str, Level]:
    """By the state's id."""
    states, cards = {r["id"]: r for _, r in src.rows["states"]}, {r["id"] for _, r in src.rows["play"]}
    crews = {r["crew"] for _, r in src.rows["crews"]}
    out: dict[str, Level] = {}

    def level(_: str, r: Json) -> Level:
        name, measures, of = StateId(r["state"]), Measures(r["measures"]), r["of"]
        if not states.get(name, {}).get("odd") or states[name]["kind"] != "flag":
            raise ValueError("a level sets a flag that is `odd`")
        if name in out:
            raise ValueError("a second level for this state")
        if measures is Measures.RUNNING and of not in cards:
            raise ValueError(f"no card {of!r}")
        if measures is Measures.RULES and of not in crews:
            raise ValueError(f"no crew {of!r}")
        if measures in KINDS:
            src.targets.target(KINDS[measures], of)
        at_most, sets, ends = SETS[r["set"]], exact(r["level"]), None if r["ends"] is None else exact(r["ends"])
        if ends is not None and (ends < sets if at_most else ends > sets):
            raise ValueError("it would end where it is set")
        return Level(measures, of, at_most, sets, ends)

    for name, made in src.each("thresholds", level):
        out[name] = made
    return out
