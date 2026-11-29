"""A rule that is on and whose taps a dry Pause refuses says so (engine orders/blocked.py; api/contract/cards/rule-blocked.txt,
"Rule blocked"): the card's input ran dry, a Pause holds it, a tap of it is refused, so the rule fires nothing while
order_states still says on. The Pause is a running mix's or one a tap left on the card."""
from dataclasses import replace

from ashfall_app.api import convert
from ashfall_app.engine import (
    Amount, AtLeast, CardDef, CardId, CardShare, Flow, Mix, Order, OrderState, Rules, Save, SaveMix, StoreDef,
    StoreId, StoreValue, TapCard, advance, decide, flatten_shares, view,
)
from ashfall_app.engine.orders.blocked import Blocked, BlockedBy
from town_mix_world import A1, A2, ALWAYS, BIG, LA, Q, TM, WORK, joiner, lane_card, orders, start, stored, world

F, WASH, MAKE = StoreId("f"), CardId("wash"), CardId("make")
LEVEL = 3 * Q
RULE = Order(AtLeast(StoreValue(F), LEVEL, LEVEL), TapCard(WASH))


def _scene(wash_in_mix: bool) -> tuple[Rules, Save]:
    """la joins town:main with a1; wash (la) takes one f a completion; make (hands) fills f, 2 a hundred seconds."""
    cards = (CardDef(WASH, WORK, lane=LA, inputs=(Amount(F, Q),)), CardDef(MAKE, 100, makes=(Flow(F, 2 * Q // 100),)))
    r = world((joiner("ja", LA, TM, A1),), cards=cards)
    r = replace(r, stores=r.stores + (StoreDef(F, BIG, 0),))
    s = start(r)
    if wash_in_mix:
        s = decide(s, r, 0, SaveMix(Mix(TM, (CardShare(A1, 5000), CardShare(WASH, 5000)))))
    return r, decide(s, r, 0, orders(*s.orders, RULE, Order(ALWAYS, TapCard(MAKE))))


def test_a_rule_on_a_card_the_mix_holds_paused_names_the_store_and_fires_nothing():
    r, s = _scene(wash_in_mix=True)
    later = advance(s, r, 200)
    v = view(later, r)
    assert stored(s, r, F, 200) >= LEVEL and lane_card(later, LA) is None, "the rule's condition holds and nothing taps"
    assert v.order_states[1] is OrderState.ON
    blocked = v.order_blocked[1]
    assert blocked is not None and blocked == Blocked(BlockedBy.PAUSED, F, blocked.resume_at)
    assert v.order_blocked[0] is None and v.order_blocked[2] is None
    wire = convert.view(later, v).order_blocked[1]
    assert wire is not None and wire.model_dump(mode="json") == {"why": "paused", "store": "f", "resume_at": blocked.resume_at}


def test_a_rule_whose_condition_does_not_hold_says_nothing():
    r, s = _scene(wash_in_mix=True)
    assert view(advance(s, r, 50), r).order_blocked == (None, None, None)


def test_the_same_rule_on_a_card_the_mix_does_not_hold_taps_and_says_nothing():
    r, s = _scene(wash_in_mix=False)
    later = advance(s, r, 200)
    assert lane_card(later, LA) == WASH
    assert view(later, r).order_blocked == (None, None, None)


def test_a_rule_with_a_fallback_that_can_act_taps_it_and_says_nothing():
    """The first action is paused in the mix but the second can act: the rule acts through it, so nothing blocks it."""
    r, s = _scene(wash_in_mix=True)
    fallback = Order(RULE.when, TapCard(WASH), or_else=(TapCard(A2),))
    s = decide(s, r, 0, orders(*s.orders[:1], fallback, s.orders[2]))
    later = advance(s, r, 200)
    assert lane_card(later, LA) == A2
    assert view(later, r).order_blocked == (None, None, None)


def _leftover(maker: bool) -> tuple[Rules, Save]:
    """The route's shape: wash (la), outside every mix, costs f a second and ran f dry while a rule tapped it; its Pause
    stays. With a maker, f builds back past the rule's level (3) but not the Pause's; without one, nothing makes f."""
    cards = (CardDef(WASH, WORK, lane=LA, costs=(Flow(F, Q),)),) + ((CardDef(MAKE, 100, makes=(Flow(F, 2 * Q // 100),)),) if maker else ())
    r = world((joiner("ja", LA, TM, A1),), cards=cards)
    r = replace(r, stores=r.stores + (StoreDef(F, BIG, LEVEL),))
    s = start(r)
    rule = RULE if maker else Order(ALWAYS, TapCard(WASH))
    return r, decide(s, r, 0, orders(*s.orders, rule, *((Order(ALWAYS, TapCard(MAKE)),) if maker else ())))


def test_a_pause_left_on_a_card_outside_the_mix_blocks_its_rule_and_names_the_store_and_level():
    r, s = _leftover(maker=True)
    later = advance(s, r, 200)
    pause = next(p for p in later.pauses if p.runner == WASH)
    assert WASH not in {c.card for c in flatten_shares(later.mixes, TM)}, "the card holds no share in the mix"
    assert LEVEL <= stored(s, r, F, 200) < pause.resume_at, "the rule's condition holds, the Pause's level is not reached"
    v = view(later, r)
    assert lane_card(later, LA) is None and v.order_states[1] is OrderState.ON
    assert v.order_blocked[1] == Blocked(BlockedBy.PAUSED, F, pause.resume_at)


def test_a_store_nothing_makes_is_spent():
    r, s = _leftover(maker=False)
    assert view(advance(s, r, 50), r).order_blocked[1] == Blocked(BlockedBy.SPENT, F, next(p.resume_at for p in advance(s, r, 50).pauses))
