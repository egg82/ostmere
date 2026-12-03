"""A card drawing a one-time pool (StoreEntry.one_time) that is empty leaves the card panel for the Completed tab, itself
and every copy of it, on a save already past that point too (a reading of the save, never stored). It is not completed
to the engine, so a mix holding it is never greyed and its share goes to the rest of the mix (engine design/mixes/spent.txt,
"ONE-TIME POOLS"). Each pool is paired with a full control."""
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    BP, CardId, CardShare, Mix, MixId, Rules, Save, SaveMix, StoreId, SwitchMix, Unlock, UnlockKind, advance, decide,
    new_save, view, QUANTITY_SCALE as Q,
)
from ashfall_app.engine.cards.counts import is_completed
from ashfall_app.engine.core.ids import HANDS
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.state import StoreState
from ashfall_app.engine.read.view import View
from tests.rules.play.playthrough import opening_rules

POOLS = [("ruin_beams", 12, "pull_beams"), ("moths_up", 24, "net_moths")]
MIX = MixId("m")


def _copies(rules: Rules, card: str) -> list[CardId]:
    got = [c.id for c in rules.cards if c.id == card or str(c.id).endswith("_" + card)]
    assert len(got) > 3, "the card has its copies"
    return got


def _opened(rules: Rules, cards: list[CardId], pool: str, items: int) -> Save:
    s = new_save(rules)
    unlocked = (*s.unlocked, *(Unlock(UnlockKind.CARD, c) for c in cards))
    stores = tuple(st for st in s.stores if st.store != StoreId(pool))
    return replace(s, unlocked=unlocked, stores=(*stores, StoreState(StoreId(pool), Segment(s.time, items * Q, 0))))


def _plain_hands_card(rules: Rules) -> CardId:
    """A hands card with no input, cost or cap: one that always runs."""
    return next(c.id for c in rules.cards if c.lane == HANDS and not c.inputs and not c.costs and c.cap is None
                and not c.fight and c.work_s > 0)


def _panels(v: View) -> tuple[set[str], set[str]]:
    return {c.card for c in v.cards}, {c.card for c in v.completed}


@pytest.mark.parametrize("pool, size, card", POOLS)
def test_an_empty_one_time_pool_moves_the_card_and_its_copies_to_completed(pool: str, size: int, card: str) -> None:
    rules = opening_rules()
    copies = _copies(rules, card)
    save = advance(_opened(rules, copies, pool, 0), rules, 60)
    shown, done = _panels(view(save, rules))
    assert not shown & set(copies) and set(copies) <= done
    assert not any(is_completed(save, rules, c) for c in copies), "the engine keeps it in play, so no mix greys"


@pytest.mark.parametrize("pool, size, card", POOLS)
def test_a_full_one_time_pool_leaves_them_in_the_panel(pool: str, size: int, card: str) -> None:
    rules = opening_rules()
    copies = _copies(rules, card)
    shown, done = _panels(view(advance(_opened(rules, copies, pool, size), rules, 60), rules))
    assert set(copies) <= shown and not done & set(copies)


@pytest.mark.parametrize("pool, size, card", POOLS)
def test_a_hands_mix_holding_the_spent_card_runs_on_with_its_share_given_to_the_rest(pool: str, size: int, card: str) -> None:
    rules = opening_rules()
    other = _plain_hands_card(rules)
    s = _opened(rules, [CardId(card), other], pool, 1)
    s = decide(s, rules, 0, SaveMix(Mix(MIX, (CardShare(CardId(card), BP // 2), CardShare(other, BP // 2)))))
    s = decide(s, rules, 0, SwitchMix(MIX))
    later = advance(s, rules, 24 * 3600)
    v = view(later, rules)
    assert card in _panels(v)[1] and MIX not in v.greyed_mixes and v.running_mix == MIX
    assert next(c for c in v.cards if c.card == other).share_bp + sum(
        g.share_bp for g in next(c for c in v.cards if c.card == other).gained) == BP
