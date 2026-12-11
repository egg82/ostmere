"""A person with one card to run: their split holds no choice, so that card takes all of their time (design/mixes/towns-mix.txt,
"One card"). Unused share idles and never moves to another card, so a lone card below BP would only waste time."""
from dataclasses import replace

from ..cards.cards import CardDef
from ..cards.counts import is_retired
from ..core.ids import CardId, LaneId
from ..core.index import index
from ..core.rules import Rules
from ..core.state import Save
from ..core.units import BP
from ..mixes.mixes import CardShare, Component, Mix
from ..unlocks.gates import is_unlocked
from ..unlocks.unlocks import Unlock, UnlockKind
from .gone import is_left
from .joins import is_joined


def split_cards(save: Save, rules: Rules, lane: LaneId) -> tuple[CardId, ...]:
    """The cards a person's split can run: on their lane, unlocked, uncapped and not retired."""
    return tuple(c.id for c in rules.cards if c.lane == lane and c.cap is None
                 and is_unlocked(save, rules, Unlock(UnlockKind.CARD, c.id)) and not is_retired(save, rules, c.id))


def sole_card(save: Save, rules: Rules, lane: LaneId) -> CardId | None:
    """The one card a joined, present person keeping their own split can run, else None (none, or more than one)."""
    ix = index(rules)
    if lane not in ix.ruled or lane in ix.pooled or is_left(save, lane) or not is_joined(save, rules, lane):
        return None
    if not any(ls.own_split for ls in save.lanes if ls.lane == lane):
        return None
    cards = split_cards(save, rules, lane)
    return cards[0] if len(cards) == 1 else None


def with_whole_sole_shares(save: Save, rules: Rules) -> Save:
    """In each mix holding a share above 0 on the lane of a person with one card to run, that person's shares become the
    one card at BP, in the place of their first share; a mix holding none of theirs, or only shares of 0, is left as it is
    (the player took them off). `save` itself when nothing changes."""
    cards = index(rules).cards
    lanes = {cards[c.card].lane for m in save.mixes for c in m.components if isinstance(c, CardShare) and c.share_bp > 0}
    sole = {lane: card for lane in lanes if (card := sole_card(save, rules, lane)) is not None}
    if not sole:
        return save
    mixes = tuple(_whole(m, sole, cards) for m in save.mixes)
    return save if mixes == save.mixes else replace(save, mixes=mixes)


def _whole(mix: Mix, sole: dict[LaneId, CardId], cards: dict[CardId, CardDef]) -> Mix:
    held = {cards[c.card].lane for c in mix.components if isinstance(c, CardShare) and c.share_bp > 0}
    kept: list[Component] = []
    done: set[LaneId] = set()
    for c in mix.components:
        lane = cards[c.card].lane if isinstance(c, CardShare) else None
        if lane is None or lane not in sole or lane not in held:
            kept.append(c)
        elif lane not in done:
            done.add(lane)
            kept.append(CardShare(sole[lane], BP))
    components = tuple(kept)
    return mix if components == mix.components else replace(mix, components=components)
