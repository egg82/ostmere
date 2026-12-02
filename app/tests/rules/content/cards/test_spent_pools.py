"""A card that draws a pool nothing refills is out of play once the pool is empty, itself and every copy of it, and a save
whose pool is already empty gets that too (the trigger is a level, not a step). Each pool is paired with a full control."""
from dataclasses import replace

import pytest

from ashfall_app.engine import CardId, StoreId, Unlock, UnlockKind, advance, new_save, QUANTITY_SCALE as Q
from ashfall_app.engine.cards.counts import is_completed
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.state import StoreState
from ashfall_app.engine.core.rules import Rules
from tests.rules.play.playthrough import opening_rules

POOLS = [("ruin_beams", 12, "pull_beams"), ("moths_up", 24, "net_moths")]


def _opened(rules: Rules, card: str, pool: str, items: int):
    s = new_save(rules)
    unlocked = (*s.unlocked, Unlock(UnlockKind.CARD, CardId(card)))
    stores = tuple(st for st in s.stores if st.store != StoreId(pool))
    return replace(s, unlocked=unlocked, stores=(*stores, StoreState(StoreId(pool), Segment(s.time, items * Q, 0))))


def _copies(rules: Rules, card: str) -> list[CardId]:
    got = [c.id for c in rules.cards if c.id == card or str(c.id).endswith("_" + card)]
    assert len(got) > 3, "the card has its copies"
    return got


@pytest.mark.parametrize("pool, size, card", POOLS)
def test_an_empty_pool_retires_the_card_and_all_its_copies(pool: str, size: int, card: str) -> None:
    rules = opening_rules()
    save = advance(_opened(rules, card, pool, 0), rules, 3600)
    assert all(is_completed(save, rules, c) for c in _copies(rules, card))


@pytest.mark.parametrize("pool, size, card", POOLS)
def test_a_full_pool_leaves_them_in_play(pool: str, size: int, card: str) -> None:
    rules = opening_rules()
    save = advance(_opened(rules, card, pool, size), rules, 3600)
    assert not any(is_completed(save, rules, c) for c in _copies(rules, card))
