"""Week eight's turn figures as a markdown table, from the saved ends of the newest chapter (`chapter-saves-unread`):
every store with its cap, each skill's level and phase, the camp's marker and the arrivals count, for each route's end as
it stands and advanced to the turn with nobody deciding (the design's "projected"). A figure that could not be read says
`unknown`, never 0. Ids and numbers only (CLAUDE.md, "Never spoil the owner").

    ASHFALL_SAVES_ROOT=... PYTHONPATH=. python -m tools.turn_figures.eight   # from app/; the table on stdout

Kept apart from tests/weektwo and tools/chapter_saves.py: every file there is part of every chapter's saved-end key
(tests/weektwo/keys.py), so an edit there rewrites every saved end."""
import sys
from collections.abc import Mapping
from typing import Protocol

from ashfall_app.engine import Rules, Save, SkillId, advance, level, value
from ashfall_app.engine.prestige.phases import phase_state
from ashfall_app.engine.unlocks.gates import store_cap
from tests.weektwo import ends, keys
from tests.weektwo.routes import UNREAD, laters
from tests.weektwo.turn_figures import items

TURN_S = 4233600
"""Week eight's turn instant (1176 h)."""
UNKNOWN = "unknown"
HEADLINE = (("arrivals", "arrivals count"), ("camp", "camp marker"))


class Ended(Protocol):
    """A route's saved end: the rules it was played under and its last save."""
    @property
    def rules(self) -> Rules: ...
    @property
    def save(self) -> Save: ...


def rows(s: Save, rules: Rules) -> dict[str, str]:
    """Every figure of `s` by label: each skill's level and phase, each store's value of its cap."""
    out = {f"level {SkillId(st.skill)}": f"{level(s, rules, SkillId(st.skill), s.time)} (phase {phase_state(s, rules, SkillId(st.skill)).phase})"
           for st in s.skills}
    for d in rules.stores:
        out[f"store {d.id}"] = f"{items(value(s, rules, d.id, s.time))} of {items(store_cap(s, rules, d.id))}"
    return out


def columns(found: Mapping[str, Ended | None]) -> list[tuple[str, dict[str, str]]]:
    """(header, rows) per route: its saved end as it stands, then advanced to the turn. A route with no saved end, or an end
    past the turn, has no rows, so every figure of that column reads `unknown`."""
    cols: list[tuple[str, dict[str, str]]] = []
    for name, p in found.items():
        if p is None:
            cols += [(f"{name} end: no saved end", {}), (f"{name} at 1176 h: no saved end", {})]
            continue
        end = p.save
        cols.append((f"{name} end ({end.time / 3600:.2f} h)", rows(end, p.rules)))
        turn = f"{name} at 1176 h (projected from {end.time / 3600:.2f} h)"
        cols.append((turn, rows(advance(end, p.rules, TURN_S), p.rules) if end.time <= TURN_S else {}))
    return cols


def text(chapter: str, found: Mapping[str, Ended | None]) -> str:
    cols = columns(found)
    first = next((p for p in found.values() if p is not None), None)
    labels = [] if first is None else [f"level {SkillId(st.skill)}" for st in first.save.skills] + [f"store {d.id}" for d in first.rules.stores]
    out = [f"Figures for week eight's turn, read from `{chapter}`'s saved ends (the newest week-seven chapter's). "
           "`unknown` is a figure that could not be read (no saved end for the route, or an end past the turn), never 0.", "",
           "| figure | " + " | ".join(h for h, _ in cols) + " |", "|---|" + "---|" * len(cols)]
    for store, name in HEADLINE:
        out.append(f"| {name} (`{store}`) | " + " | ".join(r.get(f"store {store}", UNKNOWN) for _, r in cols) + " |")
    for label in labels:
        out.append(f"| {label} | " + " | ".join(r.get(label, UNKNOWN) for _, r in cols) + " |")
    if first is None:
        out.append("| (every figure) | " + " | ".join(UNKNOWN for _ in cols) + " |")
    return "\n".join(out) + "\n"


def main() -> int:
    chapter = keys.ORDER[-1]
    found = {n: (ends.load(chapter, n, laters(chapter, n)) if ends.player_path(chapter, n).exists() else None)
             for n in UNREAD[chapter]}
    print(text(chapter, found), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
