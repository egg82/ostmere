"""A group's crew at run time: who is in a pooled lane, who of them is free, and a group card's share times its crew
(design/people/groups.txt, "GROUPS (pooled lanes)", "How a group's split runs"). mixruns._town_entries is the one reader."""
from dataclasses import dataclass

from ..people.castparts import cast_features, role_cards
from ..people.gone import is_left
from ..core.ids import CardId, LaneId
from ..core.index import index
from .mixes import CardShare, SpentShare
from ..modifiers.modifiers import Run, RunKind
from ..core.rules import Rules
from ..core.state import Save
from ..unlocks.unlocked import is_unlocked
from ..unlocks.unlocks import Unlock, UnlockKind

type Entries = tuple[tuple[CardId, int, Run], ...]
type Gains = dict[CardId, tuple[SpentShare, ...]]


@dataclass(frozen=True)
class Crew:
    """The people of one group now: the unmarked, joined, present members, and those of them holding no tap."""

    members: frozenset[LaneId]
    free: int


def _joined(save: Save, rules: Rules, lane: LaneId) -> bool:
    return is_unlocked(save, rules, Unlock(UnlockKind.JOINED, lane))


def crews(save: Save, rules: Rules) -> dict[LaneId, Crew]:
    """Each pooled lane with at least one member now."""
    busy = {ls.lane for ls in save.lanes if ls.card is not None}
    taken = taken_roles(save, rules)
    unmarked = {ls.lane for ls in save.lanes if not ls.own_split and ls.lane not in taken}
    found: dict[LaneId, set[LaneId]] = {}
    for d in rules.lanes:
        if d.group is not None and d.id in unmarked and _joined(save, rules, d.id) and not is_left(save, d.id):
            found.setdefault(d.group, set()).add(d.id)
    return {g: Crew(frozenset(m), len(m - busy)) for g, m in found.items()}


def group_crew(save: Save, rules: Rules, lane: LaneId) -> int | None:
    """The free members of pooled lane `lane` (0 with none), None for a lane that is no group."""
    if lane not in index(rules).pooled:
        return None
    found = crews(save, rules).get(lane)
    return 0 if found is None else found.free


def held_roles(save: Save, rules: Rules) -> dict[LaneId, frozenset[CardId]]:
    """Each lane holding a cast feature now, with that role's cards (people/castparts.py, role_cards), whether or not its
    person has taken the role up (taken_roles)."""
    held = {u.id for u in save.unlocked if u.kind is UnlockKind.FEATURE}
    roles = role_cards(rules)
    return {lane: roles[f] for lane, fs in cast_features(rules).items() for f in fs if f in held}


def taken_roles(save: Save, rules: Rules) -> dict[LaneId, frozenset[CardId]]:
    """The held roles whose person the player has set to the role: a saved mix holds a share above 0 on one of its cards.
    Their role's cards are then the only cards of the lane their split runs, and they are in no crew (api/contract/town/
    casting.txt, "The pick"). Until then the cast changes nothing they do."""
    held = held_roles(save, rules)
    if not held:
        return {}
    given = {c.card for m in save.mixes for c in m.components if isinstance(c, CardShare) and c.share_bp > 0}
    return {lane: cards for lane, cards in held.items() if cards & given}


def present(save: Save, rules: Rules, shares: tuple[CardShare, ...]) -> tuple[CardShare, ...]:
    """The shares that run: a card of a pooled lane with members, of a joined person who runs their own split, and on the
    lane of a person who took up their role only a card of its role; an unmarked person's own shares, and such a person's
    other cards, idle in the mix, kept."""
    found = crews(save, rules)
    cards = index(rules).cards
    pooled = index(rules).pooled
    members = frozenset(m for c in found.values() for m in c.members)
    roles = taken_roles(save, rules)
    return tuple(s for s in shares
                 if (cards[s.card].lane in found if cards[s.card].lane in pooled
                     else cards[s.card].lane not in members and _joined(save, rules, cards[s.card].lane)
                     and s.card in roles.get(cards[s.card].lane, (s.card,))))


def crewed(save: Save, rules: Rules, entries: Entries, gains: Gains) -> tuple[Entries, Gains]:
    """The entries with each group card's share, and what it gains, times the free members: none free leaves the
    share and a full run YIELDED."""
    found = crews(save, rules)
    if not found:
        return entries, gains
    cards = index(rules).cards
    free = {c: found[cards[c].lane].free for c, _, _ in entries if cards[c].lane in found}
    return (tuple(_crewed_entry(e, free.get(e[0])) for e in entries),
            {c: tuple(SpentShare(g.card, g.share_bp * free[c]) for g in got) if free.get(c) else got
             for c, got in gains.items()})


def _crewed_entry(entry: tuple[CardId, int, Run], free: int | None) -> tuple[CardId, int, Run]:
    card, share, run = entry
    if free is None:
        return entry
    if free:
        return card, share * free, run
    return card, share, Run(RunKind.YIELDED, 0, 1) if run.kind is RunKind.FULL else run
