"""One card to run (engine design/mixes/towns-mix.txt, "One card"): a person keeping their own split with one card they can
run (unlocked, uncapped, not retired) gives it all of their time, so their split offers no choice. The view names the card;
a save, a retire or a rebase that leaves it below BP raises it to BP, and the share of a retired card passes to it. While a
cast not yet resolved counts that card, working it or idling it steers the cast, so the split stays the player's."""
from dataclasses import replace

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, AfterTime, AtLeast, CardDef, CardId, CardShare, Cast, CastPick, FeatureId, Flow, Join, LaneDef, LaneId,
    Mix, MixId, Outcome, PacingCurve, Rules, Save, SaveMix, StoreDef, StoreId, TriggerDef, TriggerId, Unlock, UnlockKind,
    Unlocked, advance, decide, encode, new_save, rebase, validate_rules, view,
)

X = StoreId("x")
P1, P2 = LaneId("p1"), LaneId("p2")
A1, B1, ONE, A2 = CardId("a1"), CardId("b1"), CardId("one"), CardId("a2")
TOWN = MixId("town:main")
B1_AT, RETIRE_AT, CAST_AT = 1000, 2000, 600


def world(*, retire: CardId | None = None, extra: bool = False, cast: bool = False) -> Rules:
    """p1 joins at 1 on a1, with a one-off (capped) beside it; b1 unlocks at B1_AT; `retire` retires at RETIRE_AT. p2 never
    joins. `extra` adds a store, so the rules' digest differs and a save rebases. `cast`: a cast at CAST_AT counts a1 on p1,
    and b1 requires its feature, so b1 is p1's one role card."""
    role = (AtLeast(Unlocked(Unlock(UnlockKind.FEATURE, "lead_p1")), 1, 1),) if cast else ()
    cards = (CardDef(A1, 100, lane=P1, makes=(Flow(X, Q),)), CardDef(B1, 100, lane=P1, makes=(Flow(X, Q),), requires=role),
             CardDef(ONE, 500, lane=P1, cap=1), CardDef(A2, 100, lane=P2, makes=(Flow(X, Q),)))
    steps = [(1, Outcome(joins=(Join(P1, TOWN, A1),))), (B1_AT, Outcome(unlocks=(Unlock(UnlockKind.CARD, B1),)))]
    if retire is not None:
        steps.append((RETIRE_AT, Outcome(unlocks=(Unlock(UnlockKind.RETIRED, retire),))))
    if cast:
        steps.append((CAST_AT, Outcome(casts=(Cast("lead", (CastPick(P1, FeatureId("lead_p1"), (A1,)),)),))))
    stores = (StoreDef(X, 10**9 * Q, 0), *((StoreDef(StoreId("y"), Q, 0),) if extra else ()))
    r = Rules(stores=stores, skills=(), standing=(), curve=PacingCurve((10**9 * Q,)),
              lanes=(LaneDef(P1, True), LaneDef(P2, True)), cards=cards,
              triggers=tuple(TriggerDef(TriggerId(f"t{i}"), AfterTime(t), o) for i, (t, o) in enumerate(steps)),
              opening=tuple(Unlock(UnlockKind.CARD, c) for c in (A1, ONE, A2)))
    validate_rules(r)
    return r


def at(r: Rules, t: int) -> Save:
    return advance(new_save(r), r, t)


def shares(s: Save) -> list[tuple[str, int]]:
    return [(c.card, c.share_bp) for m in s.mixes for c in m.components if isinstance(c, CardShare)]


def sole(s: Save, r: Rules) -> dict[str, str | None]:
    return {b.lane: b.sole_card for b in view(s, r).lanes}


def save_mix(r: Rules, s: Save, *parts: tuple[CardId, int]) -> Save:
    return decide(s, r, s.time, SaveMix(Mix(TOWN, tuple(CardShare(c, bp) for c, bp in parts))))


def test_one_card_to_run_is_named_on_the_lane_bar_and_a_one_off_is_not_counted():
    r = world()
    assert sole(at(r, 500), r) == {"hands": None, P1: A1, P2: None}


def test_a_second_card_to_run_brings_the_split_back():
    r = world()
    assert sole(at(r, B1_AT + 1), r)[P1] is None


def test_a_lone_card_saved_below_a_whole_share_is_raised_to_it():
    r = world()
    assert shares(save_mix(r, at(r, 500), (A1, 5000))) == [(A1, 10000)]


def test_with_two_cards_to_run_a_split_stands_even_with_one_taken_off():
    """The card taken off can still run, so the split is still the player's: its control stays on the page."""
    r = world()
    s = save_mix(r, at(r, B1_AT + 1), (A1, 5000), (B1, 5000))
    assert shares(s) == [(A1, 5000), (B1, 5000)]
    assert shares(save_mix(r, s, (A1, 5000))) == [(A1, 5000)]


def test_a_person_whose_card_the_player_took_off_stays_off_and_a_share_of_0_is_raised():
    r = world()
    assert shares(save_mix(r, at(r, 500))) == []
    assert shares(save_mix(r, at(r, 500), (A1, 0))) == [(A1, 10000)]


def test_while_a_pending_cast_counts_the_card_the_split_is_the_players_even_at_0_and_the_cast_ends_it():
    """The cast changes nothing p1 does: a1 is their one card again once no cast reads it. b1, their one role card, is
    offered when it unlocks and leaves a1 sole; a share on b1 takes the role up, and b1 takes all of their time."""
    r = world(cast=True)
    s = save_mix(r, at(r, 500), (A1, 0))
    assert sole(s, r)[P1] is None and shares(s) == [(A1, 0)]
    assert shares(save_mix(r, s, (A1, 5000))) == [(A1, 5000)]
    cast = advance(s, r, CAST_AT + 1)
    assert Unlock(UnlockKind.FEATURE, "lead_p1") in cast.unlocked
    assert sole(cast, r)[P1] == A1 and shares(cast) == [(A1, 10000)]
    offered = advance(cast, r, B1_AT + 1)
    assert sole(offered, r)[P1] == A1 and shares(offered) == [(A1, 10000)]
    taken = save_mix(r, offered, (A1, 5000), (B1, 5000))
    assert sole(taken, r)[P1] == B1 and shares(taken) == [(B1, 10000)]


def test_a_retired_card_passes_its_share_to_the_one_left_and_its_run_ends():
    r = world(retire=A1)
    s = save_mix(r, at(r, B1_AT + 1), (A1, 10000))
    after = advance(s, r, RETIRE_AT + 1)
    assert shares(after) == [(B1, 10000)]
    cards = {c.card: c for c in view(after, r).cards}
    assert A1 not in cards   # a retired town card leaves the view's cards
    assert cards[B1].share_bp == 10000 and cards[B1].bar.rate > 0


def test_a_retired_card_beside_a_split_leaves_the_other_card_whole():
    r = world(retire=A1)
    s = save_mix(r, at(r, B1_AT + 1), (A1, 3000), (B1, 7000))
    assert shares(advance(s, r, RETIRE_AT + 1)) == [(B1, 10000)]


def test_a_save_holding_a_lone_card_below_a_whole_share_comes_back_whole_from_a_rebase():
    old = world()
    s = at(old, 500)
    lowered = replace(s, mixes=tuple(replace(m, components=(CardShare(A1, 5000),)) for m in s.mixes))
    assert shares(lowered) == [(A1, 5000)]
    assert shares(rebase(encode(lowered, old), world(extra=True))) == [(A1, 10000)]
