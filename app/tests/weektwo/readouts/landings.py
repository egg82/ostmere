"""The visit readout's row for what a chapter's new things bring to decide: each visit that returns to a hands card it had
not had at the visit before, with the decide counts of it and the visits after it (FIRST in all), and those visits'
decides beside every visit's. A readout, never failed. Card ids only (CLAUDE.md, "Never spoil the owner")."""
from ashfall_app.engine import HANDS, Rules, Save, UnlockKind
from tests.daythree.counters import counters as dc
from tests.daythree.counters import visits
from tests.daythree.play.chapter import Later
from tests.daytwo.play.player import DayTwoPlayer
from tests.weekone import verdicts as v1

FIRST = 2
"""How many visits from a landing count as its first: the one that finds the card and the next."""


def hands_cards(save: Save, rules: Rules) -> frozenset[str]:
    """The hands cards unlocked in `save` (town copies left out: they come with the hands card or a join)."""
    hands = {str(c.id) for c in rules.cards if c.lane == HANDS}
    return frozenset(str(u.id) for u in save.unlocked if u.kind is UnlockKind.CARD) & hands


def landed(p: DayTwoPlayer, later: Later) -> dict[str, tuple[str, ...]]:
    """By visit label, the hands cards its return finds that the chapter's visit before it (or the visit before the
    chapter, for its first) did not: unlocked in that visit or the absence after it."""
    first, last = v1.span(p, later)
    vs = visits.visits_of(p)[max(first - 2, 0):last]
    out: dict[str, tuple[str, ...]] = {}
    for a, b in zip(vs, vs[1:]):
        new = hands_cards(b.returned, p.rules) - hands_cards(a.returned, p.rules)
        if new:
            out[b.label] = tuple(sorted(new))
    return out


def rate(n: int, decide: int) -> str:
    return f"{n} visits, decide {decide}" + (f" ({decide / n:.2f} a visit)" if n else "")


def line(new: dict[str, tuple[str, ...]], found: list[dc.Counts]) -> str:
    """The row: each landing with its first visits' decides, then those visits together (each counted once where two
    landings' first visits overlap) beside every visit of the chapter."""
    labels = [c.label for c in found]
    decide = {c.label: c.decide for c in found}
    windows = {v: labels[labels.index(v):labels.index(v) + FIRST] for v in labels if v in new}
    if not windows:
        return "  after a new card: none"
    each = "; ".join(f"{v} {', '.join(new[v])} decide {' '.join(str(decide[w]) for w in ws)}" for v, ws in windows.items())
    inside = {w for ws in windows.values() for w in ws}
    return (f"  after a new card: {each}; first {FIRST} visits after one: {rate(len(inside), sum(decide[w] for w in inside))}"
            f"; every visit: {rate(len(found), sum(decide.values()))}")
