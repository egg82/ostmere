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

from ashfall_app.rules.casts import cast_lanes, feature_id
from ashfall_app.rules.refs import outcomes
from ashfall_app.rules.schema import CHAPTERS, OPENING, Opening, chapter_ends, load_opening

NAMES = ("town",)


def cast_picks(o: Opening) -> dict[str, str]:
    """Each role `o`'s outcomes cast, in outcome order, and the lane a cast with no counts picks: the earliest declared of
    its candidates that holds no role yet (api/contract/town/casting.txt, "The pick", steps 1 and 4)."""
    picks: dict[str, str] = {}
    for _, out in outcomes(o):
        for c in out.casts:
            if (lane := next((x for x in cast_lanes(o, c) if x not in picks.values()), None)) is not None:
                picks[c.role] = lane
    return picks


def town_managed(o: Opening, whole: Opening | None = None) -> tuple[dict[str, int], dict[str, list[str]]]:
    """(people holding their own split with more than one card to run, or with one that a cast still to come counts, each
    with their count of cards to run; each group with a member: its members), at the end of `o`'s content, `whole` being
    the whole game's (None: `o` is). A person's mark is their last mark's, else whether any join of theirs kept their own
    split; the lane a cast picks is read as having taken up its role, as a route does when the line naming it fires, so
    it leaves its crew and keeps its own split of the role's cards from then (casting.txt, "The pick"): its cards to run
    are its role cards alone, those whose requires hold the role's feature (role_runs), and with one it has no split to
    tune. The lane a cast stands for, and the candidate a mark or retire
    waiting on a cast feature counts for, is the pick a cast with no counts makes (cast_picks); the route readouts
    (weektwo's role lines) show the pick played.

    Cards to run approximate the engine's (people/sole.py, unlocked, uncapped and not retired at run time) from what the
    content declares: an uncapped card on the lane that the start or some outcome unlocks and no outcome retires. It
    reads every outcome as landed, so a card unlocked or retired by an outcome that has not yet fired counts as if it had.
    A cast is still to come when `whole` declares it and `o` does not, which stands for its resolving point: until then a
    candidate's one card is a choice, since working it or idling it steers the cast (people/sole.py, cast_reads)."""
    people = {x.id: x for x in o.lanes if x.ruled and not x.pooled and not x.station}
    picks = cast_picks(o)
    picked = {feature_id(c.role, x): picks.get(c.role) == x for _, out in outcomes(o) for c in out.casts for x in cast_lanes(o, c)}
    unpicked = {f"trigger {t.id}" for t in o.triggers
                if any(r.unlock_kind == "feature" and r.id is not None and picked.get(r.id) is False for r in t.requires)}
    joined: dict[str, bool] = {}
    marked: dict[str, bool] = {}
    left: set[str] = set()
    unlocked = {u.id for u in o.start if u.unlock_kind == "card"}
    retired: set[str] = set()
    roles: dict[str, str] = {}
    for where, out in outcomes(o):
        for j in out.joins:
            joined[j.lane] = joined.get(j.lane, False) or j.own_split
        for m in out.marks if where not in unpicked else ():
            marked[m.lane] = m.own_split
        for c in out.casts if where not in unpicked else ():
            if c.role in picks:
                marked[picks[c.role]] = True
                roles[picks[c.role]] = feature_id(c.role, picks[c.role])
        left |= {x.lane for x in out.leaves}
        unlocked |= {u.id for u in out.unlocks if u.unlock_kind == "card"}
        retired |= {u.id for u in out.unlocks if u.unlock_kind == "retired" and where not in unpicked}
    runs = {lane: sum(1 for c in o.cards if c.lane == lane and c.cap is None and c.id in unlocked and c.id not in retired)
            for lane in people} | role_runs(o, roles, unlocked - retired)
    here = [x for x in people if x in joined and x not in left]
    split = [x for x in here if marked.get(x, joined[x])]
    declared = {(c.role, tuple(c.lanes or ())) for _, out in outcomes(o) for c in out.casts}
    later = [c for _, out in (outcomes(whole) if whole else ()) for c in out.casts
             if (c.role, tuple(c.lanes or ())) not in declared]
    counted = {x for c in later for x in c.lanes or () for pat in c.patterns if pat.replace("{lane}", x) in unlocked - retired}
    own = {x: runs[x] for x in split if runs[x] > 1 or (runs[x] == 1 and x in counted and x not in roles)}
    groups: dict[str, list[str]] = {}
    for x in here:
        if x not in split and (g := people[x].group) is not None:
            groups.setdefault(g, []).append(x)
    return own, groups


def role_runs(o: Opening, roles: dict[str, str], live: set[str]) -> dict[str, int]:
    """Each cast lane's cards to run: its uncapped cards in `live` whose requires hold an `unlocked` at_least condition (a
    value of 1 or more) on the lane's role feature (`roles`, lane to feature), read from that field and never from ids."""
    return {lane: sum(1 for c in o.cards if c.lane == lane and c.cap is None and c.id in live
                      and any(r.test == "at_least" and r.subject_kind == "unlocked" and r.unlock_kind == "feature"
                              and r.id == f and r.value >= 1 for r in c.requires))
            for lane, f in roles.items()}


def sizes(groups: dict[str, list[str]]) -> str:
    """Each crew's size and multiplier, in the groups' order, then the spread between the largest and the smallest."""
    if not groups:
        return "-"
    n = [len(m) for _, m in sorted(groups.items())]
    return f"{' '.join(map(str, n))} | {' '.join(f'x{k}' for k in n)} | spread {(max(n) - min(n)) * 100 // max(n)}%"


def line(chapter: str, o: Opening, whole: Opening) -> str:
    own, groups = town_managed(o, whole)
    crews = " ".join(f"{g}({' '.join(m)})" for g, m in sorted(groups.items()))
    people = " ".join(f"{x}:{n}" for x, n in own.items())
    return f"  {chapter:18s} {len(own) + len(groups):2d}  {people or '-'} | {crews or '-'} | {sizes(groups)}"


def render(prefixes: list[tuple[str, Opening]]) -> str:
    """One line per chapter end: how many things, the people keeping their own split with their cards to run, each group
    and its members, then the groups' sizes, multipliers and spread."""
    head = "chapter end      things  people keeping their own split:cards to run | groups (members) | sizes | multipliers | spread"
    return "\n".join([head, *(line(name, o, prefixes[-1][1]) for name, o in prefixes)])


def readouts() -> dict[str, str]:
    first = load_opening(OPENING, ())
    return {"town": render(list(zip((c.stem for c in CHAPTERS), chapter_ends(first, CHAPTERS))))}


if __name__ == "__main__":
    print(readouts()["town"])
    sys.exit(0)
