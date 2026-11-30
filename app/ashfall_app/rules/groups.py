"""Groups as authored (engine design/people/groups.txt, "GROUPS (pooled lanes)", "Content"): the checks on pooled lanes, groups, marks
and unmarked joins, and the unlocks a person's move into their group carries. Raises ValueError naming the entry
(refs.fail)."""
from typing import TYPE_CHECKING

from .entries.entries import OutcomeEntry, UnlockEntry
from .refs import fail, need, outcomes

if TYPE_CHECKING:
    from .entries.lane_entries import LaneEntry
    from .schema import Opening


def with_crews(lanes: "list[LaneEntry]") -> "list[LaneEntry]":
    """`lanes` with each lane that lists `crews` and has no group set to its smallest crew: the one with the most members
    among the lanes before it, a tie going to the first listed (docs/decisions/people.md, "Groups follow what people
    can do"). A lane is placed once, in the chapter that declares it."""
    pooled: set[str] = set()
    size: dict[str, int] = {}
    out: list[LaneEntry] = []
    for x in lanes:
        if x.pooled:
            pooled.add(x.id)
        if x.crews and x.group is None:
            unknown = [c for c in x.crews if c not in pooled]
            if unknown:
                fail(f"lane {x.id}", f"crews {', '.join(unknown)} are not pooled lanes declared before it")
            x = x.model_copy(update={"group": min(x.crews, key=lambda c: size.get(c, 0)), "crews": []})
        elif x.crews:
            fail(f"lane {x.id}", "sets both group and crews")
        if x.group is not None:
            size[x.group] = size.get(x.group, 0) + 1
        out.append(x)
    return out


def check_groups(o: "Opening") -> None:
    """A pooled lane is ruled, has no name, group or `told`; `kind` is on a pooled lane only; a group names a pooled lane;
    `tied` is on a pooled lane only and names a ruled person; marks only in a trigger's or an
    answer's outcome, each of a ruled person's lane; an unmarked join or an unmarking needs a group on the lane."""
    pooled = {x.id for x in o.lanes if x.pooled}
    people = {x.id: x for x in o.lanes if x.ruled and not x.pooled and not x.station}
    cards = {c.id: c for c in o.cards}
    for x in o.lanes:
        if x.pooled and (not x.ruled or x.name_key is not None or x.group is not None or x.told is not None):
            fail(f"lane {x.id}", "a pooled lane is ruled and has no name_key, group or told")
        if x.kind is not None and not x.pooled:
            fail(f"lane {x.id}", "kind is only on a pooled lane")
        if x.group is not None and x.group not in pooled:
            fail(f"lane {x.id}", f"group {x.group} is not a pooled lane")
        if x.tied is not None and not x.pooled:
            fail(f"lane {x.id}", "tied is only on a pooled lane")
        if x.tied is not None and x.tied not in people:
            fail(f"lane {x.id}", f"tied {x.tied} is not a ruled person's lane")
    once = {f"trigger {t.id}" for t in o.triggers} | {f"answer {a.id}" for x in o.offers for a in x.answers}
    for where, out in outcomes(o):
        for j in out.joins:
            if not j.own_split and people.get(j.lane) is not None and people[j.lane].group is None:
                fail(where, f"joins {j.lane} without its own split, and the lane has no group")
            group = people[j.lane].group if j.lane in people else None
            if not j.own_split and j.card is not None and (j.card not in cards or cards[j.card].lane != group
                                                           or cards[j.card].cap is not None):
                fail(where, f"joins {j.lane} without its own split, and card {j.card} is not an uncapped card on its group")
        if out.marks and where not in once:
            fail(where, "only a trigger's or an answer's outcome marks a person")
        for m in out.marks:
            need(where, "person's lane", m.lane, list(people))
            if not m.own_split and people[m.lane].group is None:
                fail(where, f"unmarks {m.lane}, which has no group")
    check_crew_work(o)
    check_own_town_cards(o)


def check_own_town_cards(o: "Opening") -> None:
    """A town card's `own` lanes are on its `lanes`, and each has the hand-written card of the pattern's id."""
    cards = {c.id: c.lane for c in o.cards}
    for tc in o.town_cards:
        for lane in tc.own:
            card = tc.id.replace("{lane}", lane)
            if lane not in tc.lanes:
                fail(f"town card {tc.id}", f"own lane {lane} is not in its lanes")
            if cards.get(card) != lane:
                fail(f"town card {tc.id}", f"own lane {lane} has no hand-written card {card} on it")


def check_crew_work(o: "Opening") -> None:
    """A crew takes a town card by its `kinds`, never by being listed in `lanes`; and a town card some crew member can do says
    its kinds (`[]` for "not crew work"), so a new job cannot silently miss the crew it belongs to."""
    pooled = {x.id for x in o.lanes if x.pooled}
    members = {x.id for x in o.lanes if x.group is not None}
    for tc in o.town_cards:
        listed = sorted(pooled & set(tc.lanes))
        if listed:
            fail(f"town card {tc.id}", f"lists crews {', '.join(listed)} in lanes: a crew takes a card by its `kinds`")
        if tc.kinds is None and members & set(tc.lanes):
            fail(f"town card {tc.id}", "is done by a crew member and has no `kinds`: name its kinds, or `kinds = []` if it is not crew work")


def crew_copies(o: "Opening") -> dict[str, list[str]]:
    """Each town card's person copies' ids mapped to its crew copies' ids: the copies of the crews whose `kind` is one of
    the card's `kinds`, those the card has (a crew's copies are made when both are declared)."""
    cards = {c.id for c in o.cards}
    crews = [x for x in o.lanes if x.pooled and x.kind is not None]
    out: dict[str, list[str]] = {}
    for tc in o.town_cards:
        mine = [i for c in crews if c.kind in (tc.kinds or ()) and (i := tc.id.replace("{lane}", c.id)) in cards]
        for lane in tc.lanes:
            out.setdefault(tc.id.replace("{lane}", lane), []).extend(mine)
    return out


def with_crew_unlocks(o: "Opening", earlier: "Opening") -> "Opening":
    """`o`, a chapter's merge onto `earlier`, with each outcome the chapter adds that unlocks a person's copy of a town card
    also unlocking the crews' copies of it that exist by then: a crew's job comes with the people's, not at its next join.
    An outcome that joins a person to their group also unlocks the group's copies whose person copies an outcome of an
    earlier chapter unlocks, bar a card that names a store some outcome unlocks and does not wait on it (the same chapter's are added where they unlock, and a later outcome unlocking another person's copy adds it again, harmlessly). Run per
    chapter, so an outcome before a crew is declared leaves that crew's copy to its join."""
    crew_of = crew_copies(o)
    if not any(crew_of.values()):
        return o
    group_of = {x.id: x.group for x in o.lanes if x.group is not None}
    lane_of = {c.id: c.lane for c in o.cards}
    gated = {u.id for _, x in outcomes(o) for u in x.unlocks if u.unlock_kind == "store"}
    plain = {c.id for c in o.cards if not ({f.store for f in [*c.inputs, *c.drains, *c.costs]} & gated)
             or all(any(r.id == f.store for r in c.requires) for f in [*c.inputs, *c.drains, *c.costs] if f.store in gated)}
    reached = {c for _, x in outcomes(earlier) for u in x.unlocks if u.unlock_kind == "card"
               for c in crew_of.get(u.id, ()) if c in plain}

    def out(x: OutcomeEntry) -> OutcomeEntry:
        have = {u.id for u in x.unlocks if u.unlock_kind == "card"}
        groups = {group_of[m] for m in [j.lane for j in x.joins if not j.own_split] + [m.lane for m in x.marks if not m.own_split]
                  if m in group_of}
        want = [c for u in x.unlocks if u.unlock_kind == "card" for c in crew_of.get(u.id, ())] + [c for c in sorted(reached) if lane_of[c] in groups]
        added = [UnlockEntry(unlock_kind="card", id=c) for c in dict.fromkeys(want) if c not in have]
        return x.model_copy(update={"unlocks": [*x.unlocks, *added]}) if added else x

    cards, triggers = {c.id for c in earlier.cards}, {t.id for t in earlier.triggers}
    offers = {x.id for x in earlier.offers}
    return o.model_copy(update={
        "cards": [c if c.id in cards else c.model_copy(update={"outcome": out(c.outcome), "finished": out(c.finished)})
                  for c in o.cards],
        "triggers": [t if t.id in triggers else t.model_copy(update={"outcome": out(t.outcome)}) for t in o.triggers],
        "offers": [x if x.id in offers else x.model_copy(update={"answers": [a.model_copy(update={"outcome": out(a.outcome)})
                                                                              for a in x.answers]}) for x in o.offers],
    })


def with_group_unlocks(o: "Opening") -> "Opening":
    """`o` with each outcome that hands a person to their group (an unmarked join, an unmarking) also unlocking the
    group's cards: unlocks only grow, so a second member's copy is a no-op. A group card some outcome unlocks, by name or
    with its person copies (with_crew_unlocks), is left to that outcome: a later chapter's job reaches the group with
    the hands' card, not at a join before it."""
    group_of = {x.id: x.group for x in o.lanes if x.group is not None}
    if not group_of:
        return o
    named = {u.id for _, out in outcomes(o) for u in out.unlocks if u.unlock_kind == "card"}

    def out(x: OutcomeEntry) -> OutcomeEntry:
        lanes = [j.lane for j in x.joins if not j.own_split] + [m.lane for m in x.marks if not m.own_split]
        added = [UnlockEntry(unlock_kind="card", id=c.id)
                 for g in dict.fromkeys(group_of[lane] for lane in lanes if lane in group_of)
                 for c in o.cards if c.lane == g and c.id not in named]
        return x.model_copy(update={"unlocks": [*x.unlocks, *added]}) if added else x

    return o.model_copy(update={
        "triggers": [t.model_copy(update={"outcome": out(t.outcome)}) for t in o.triggers],
        "offers": [x.model_copy(update={"answers": [a.model_copy(update={"outcome": out(a.outcome)}) for a in x.answers]})
                   for x in o.offers],
    })
