"""The Town view's readout: at each chapter's end, the things the Town view asks the player to tune, by id. A thing is a
person keeping their own split who has more than one card to run, or one that a cast still to come counts, or a group
with a joined member who does not; any other person with one card to run works it with all of their time and has no
split to tune, a station (the pot) is neither, and a person who left is gone. How many is a feel ("five-ish", owner,
2026-11-25), so this reports and fails nothing (docs/decisions/people.md, "The mark: who keeps their own split"). Beside each crew goes its size, its multiplier and how
far apart the crews are: a crew card runs at its share times the crew's members, so with no member busy the multiplier is
the size ("relatively even, within some percentage", owner, 2026-11-26; the spread is the largest crew's lead over the
smallest, as a share of the largest). Ids only (CLAUDE.md, "Never spoil the owner").

    python -m tests.rules.play.readouts.town_readout     # from app/: print it
"""
import sys

from ashfall_app.rules.refs import outcomes
from ashfall_app.rules.schema import CHAPTERS, OPENING, Opening, chapter_ends, load_opening

NAMES = ("town",)


def town_managed(o: Opening, whole: Opening | None = None) -> tuple[list[str], dict[str, list[str]]]:
    """(people holding their own split with more than one card to run, or with one that a cast still to come counts, each
    group with a member: its members), at the end of `o`'s content, `whole` being the whole game's (None: `o` is). A person's mark is their last mark's, else whether any join of theirs kept their own split. A
    mark or retire whose trigger waits on a cast feature counts only for the candidate a cast with no counts picks, the
    earliest declared of its `lanes`.

    Cards to run approximate the engine's (people/sole.py, unlocked, uncapped and not retired at run time) from what the
    content declares: an uncapped card on the lane that the start or some outcome unlocks and no outcome retires. It
    reads every outcome as landed, so a card unlocked or retired by an outcome that has not yet fired counts as if it had.
    A cast is still to come when `whole` declares it and `o` does not, which stands for its resolving point: until then a
    candidate's one card is a choice, since working it or idling it steers the cast (people/sole.py, cast_reads)."""
    people = {x.id: x for x in o.lanes if x.ruled and not x.pooled and not x.station}
    picked = {f"{c.role}_{lane}": lane == c.lanes[0] for _, out in outcomes(o) for c in out.casts if c.lanes for lane in c.lanes}
    unpicked = {f"trigger {t.id}" for t in o.triggers
                if any(r.unlock_kind == "feature" and r.id is not None and picked.get(r.id) is False for r in t.requires)}
    joined: dict[str, bool] = {}
    marked: dict[str, bool] = {}
    left: set[str] = set()
    unlocked = {u.id for u in o.start if u.unlock_kind == "card"}
    retired: set[str] = set()
    for where, out in outcomes(o):
        for j in out.joins:
            joined[j.lane] = joined.get(j.lane, False) or j.own_split
        for m in out.marks if where not in unpicked else ():
            marked[m.lane] = m.own_split
        left |= {x.lane for x in out.leaves}
        unlocked |= {u.id for u in out.unlocks if u.unlock_kind == "card"}
        retired |= {u.id for u in out.unlocks if u.unlock_kind == "retired" and where not in unpicked}
    runs = {lane: sum(1 for c in o.cards if c.lane == lane and c.cap is None and c.id in unlocked and c.id not in retired)
            for lane in people}
    here = [x for x in people if x in joined and x not in left]
    split = [x for x in here if marked.get(x, joined[x])]
    declared = {(c.role, tuple(c.lanes or ())) for _, out in outcomes(o) for c in out.casts}
    later = [c for _, out in (outcomes(whole) if whole else ()) for c in out.casts
             if (c.role, tuple(c.lanes or ())) not in declared]
    counted = {x for c in later for x in c.lanes or () for pat in c.patterns if pat.replace("{lane}", x) in unlocked - retired}
    own = [x for x in split if runs[x] > 1 or (runs[x] == 1 and x in counted)]
    groups: dict[str, list[str]] = {}
    for x in here:
        if x not in split and (g := people[x].group) is not None:
            groups.setdefault(g, []).append(x)
    return own, groups


def sizes(groups: dict[str, list[str]]) -> str:
    """Each crew's size and multiplier, in the groups' order, then the spread between the largest and the smallest."""
    if not groups:
        return "-"
    n = [len(m) for _, m in sorted(groups.items())]
    return f"{' '.join(map(str, n))} | {' '.join(f'x{k}' for k in n)} | spread {(max(n) - min(n)) * 100 // max(n)}%"


def line(chapter: str, o: Opening, whole: Opening) -> str:
    own, groups = town_managed(o, whole)
    crews = " ".join(f"{g}({' '.join(m)})" for g, m in sorted(groups.items()))
    return f"  {chapter:18s} {len(own) + len(groups):2d}  {' '.join(own) or '-'} | {crews or '-'} | {sizes(groups)}"


def render(prefixes: list[tuple[str, Opening]]) -> str:
    """One line per chapter end: how many things, the people keeping their own split, each group and its members, then
    the groups' sizes, multipliers and spread."""
    head = "chapter end      things  people keeping their own split | groups (members) | sizes | multipliers | spread"
    return "\n".join([head, *(line(name, o, prefixes[-1][1]) for name, o in prefixes)])


def readouts() -> dict[str, str]:
    first = load_opening(OPENING, ())
    return {"town": render(list(zip((c.stem for c in CHAPTERS), chapter_ends(first, CHAPTERS))))}


if __name__ == "__main__":
    print(readouts()["town"])
    sys.exit(0)
