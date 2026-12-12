"""A person with one card to run: their split holds no choice, so that card takes all of their time (design/mixes/towns-mix.txt,
"One card"). Unused share idles and never moves to another card, so a lone card below BP would only waste time."""
from dataclasses import replace

from ..cards.cards import CardDef, Cast
from ..cards.counts import is_retired
from ..core.derived import derived
from ..core.ids import CardId, LaneId
from ..core.index import index
from ..core.rules import Rules
from ..core.state import Save
from ..core.units import BP
from ..mixes.groups import held_roles, taken_roles
from ..mixes.mixes import CardShare, Component, Mix
from ..unlocks.gates import is_unlocked
from ..unlocks.unlocks import Unlock, UnlockKind
from .castparts import all_casts, cast_features
from .gone import is_left
from .joins import is_joined


def split_cards(save: Save, rules: Rules, lane: LaneId) -> tuple[CardId, ...]:
    """The cards a person's split can run: on their lane, unlocked, uncapped and not retired; once they took up their role,
    of that role only, and until then none of it, so the cast leaves their split as it was (api/contract/town/casting.txt,
    "The pick")."""
    role = taken_roles(save, rules).get(lane)
    offered = held_roles(save, rules).get(lane, frozenset())
    return tuple(c.id for c in rules.cards if c.lane == lane and c.cap is None
                 and (c.id not in offered if role is None else c.id in role)
                 and is_unlocked(save, rules, Unlock(UnlockKind.CARD, c.id)) and not is_retired(save, rules, c.id))


def sole_card(save: Save, rules: Rules, lane: LaneId) -> CardId | None:
    """The one card a joined, present person keeping their own split, or who took up their role, can run, else None (none,
    more than one, or while a cast not yet resolved reads it: working it or idling it steers who the cast picks, so the
    split is a choice)."""
    ix = index(rules)
    if lane not in ix.ruled or lane in ix.pooled or is_left(save, lane) or not is_joined(save, rules, lane):
        return None
    if not any(ls.own_split for ls in save.lanes if ls.lane == lane) and lane not in taken_roles(save, rules):
        return None
    cards = split_cards(save, rules, lane)
    return cards[0] if len(cards) == 1 and not cast_reads(save, rules, lane, cards[0]) else None


def cast_reads(save: Save, rules: Rules, lane: LaneId, card: CardId) -> bool:
    """A cast not yet resolved (none of its picks' features held) counts `card` on `lane`, and `lane` can still be picked
    (it holds no cast feature): api/contract/town/casting.txt, "CASTING"."""
    held = {u.id for u in save.unlocked if u.kind is UnlockKind.FEATURE}
    if cast_features(rules).get(lane, frozenset()) & held:
        return False
    casts = derived(rules, "_counting_casts", _counting).get((lane, card), ())
    return any(not any(p.feature in held for p in c.picks) for c in casts)


def _counting(rules: Rules) -> dict[tuple[LaneId, CardId], tuple[Cast, ...]]:
    """Each lane and card a cast counts, with the casts that count it."""
    found: dict[tuple[LaneId, CardId], list[Cast]] = {}
    for c in all_casts(rules):
        for p in c.picks:
            for card in p.counted:
                if card is not None:
                    found.setdefault((p.lane, card), []).append(c)
    return {k: tuple(v) for k, v in found.items()}


def with_whole_sole_shares(save: Save, rules: Rules) -> Save:
    """In each mix holding a share on the lane of a person with one card to run, that person's shares become the one card
    at BP, in the place of their first share, a share of 0 included; a mix holding none of theirs is left as it is (the
    player took the card off, which a tap on its face undoes). `save` itself when nothing changes."""
    cards = index(rules).cards
    lanes = {cards[c.card].lane for m in save.mixes for c in m.components if isinstance(c, CardShare)}
    sole = {lane: card for lane in lanes if (card := sole_card(save, rules, lane)) is not None}
    if not sole:
        return save
    mixes = tuple(_whole(m, sole, cards) for m in save.mixes)
    return save if mixes == save.mixes else replace(save, mixes=mixes)


def _whole(mix: Mix, sole: dict[LaneId, CardId], cards: dict[CardId, CardDef]) -> Mix:
    kept: list[Component] = []
    done: set[LaneId] = set()
    for c in mix.components:
        lane = cards[c.card].lane if isinstance(c, CardShare) else None
        if lane is None or lane not in sole:
            kept.append(c)
        elif lane not in done:
            done.add(lane)
            kept.append(CardShare(sole[lane], BP))
    components = tuple(kept)
    return mix if components == mix.components else replace(mix, components=components)
