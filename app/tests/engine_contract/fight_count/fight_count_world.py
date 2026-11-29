"""Fixtures for a fighting trip's count (engine/design/combat/fights.txt, "A fighting trip's count", invariant 192), built from that
part and the engine's public names alone, on fight_world's fight card (its `lost`, loses and wounds) with the count named by
the card's fight as `fought`. TOWN is a card with no fight, adding to the count in its outcome."""
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, Amount, CardDef, CardId, CardShare, FightDef, Mix, MixId, Outcome, Rules, Save, SaveMix, StoreDef,
    StoreId, SwitchMix, decide, new_save, validate_rules,
)
from fight_world import BIG, HAND, HUNT, K, LOST, WOLF, world as fight_world

COUNT, SPARE = StoreId("trips"), StoreId("spare")
TOWN = CardId("town")
WORK_S = 100
MIX = MixId("count_mix")


def kills(*rows: int) -> pytest.MarkDecorator:
    """Marks the test as one that must go red for these rows of MUTANTS.txt."""
    return pytest.mark.kills(*rows)


def with_count(r: Rules) -> Rules:
    """fight_world's fight card (a lump win, a flow, a loss line) now names the count store as its `fought`; the standing
    raid keeps its own tallies; a spare store serves the controls."""
    card = r.cards[0]
    assert card.fight is not None
    return replace(r, stores=(*r.stores, StoreDef(COUNT, BIG), StoreDef(SPARE, BIG)),
                   cards=(replace(card, fight=replace(card.fight, fought=COUNT)),))


def town(adds: int = Q, store: StoreId = COUNT) -> CardDef:
    return CardDef(TOWN, WORK_S, skill=K, outcome=Outcome(stores=(Amount(store, adds),)))


def counted(p: int = 3, t: int = 3) -> Rules:
    """The fighting trip alone (a side of strength p against a threat of t)."""
    r = with_count(fight_world(p, t))
    validate_rules(r)
    return r


def with_town(r: Rules, adds: int = Q) -> Rules:
    return replace(r, cards=(*r.cards, town(adds)))


def free_twin(r: Rules) -> Rules:
    """The trip with the fight taken off and the count written as one unit in its outcome: what the contract says a fight
    card's count is whatever the odds."""
    c = r.cards[0]
    return replace(r, cards=(replace(c, fight=None, outcome=Outcome(stores=(*c.outcome.stores, Amount(COUNT, Q)))),))


def mixed(r: Rules, card: CardId = HUNT) -> Save:
    s = new_save(r)
    s = decide(s, r, s.time, SaveMix(Mix(MIX, (CardShare(card, 10_000),))))
    return decide(s, r, s.time, SwitchMix(MIX))


__all__ = ["BIG", "COUNT", "HAND", "HUNT", "LOST", "MIX", "SPARE", "TOWN", "WOLF", "WORK_S", "FightDef", "counted",
           "free_twin", "kills", "mixed", "town", "with_count", "with_town"]
