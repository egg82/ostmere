"""A fighting trip's count (engine/design/combat/fights.txt, "A fighting trip's count" and invariant 192): a card's `fought` rises
one unit on every completion, won or lost, with no odds entry; a card with no fight may add to it in its outcome. Written
blind from that part alone."""
from hypothesis import given, strategies as st

from ashfall_app.engine import QUANTITY_SCALE as Q, TapCard, advance, decide, new_save, validate_rules, value
from contract_gen import few
from fight_world import loss_bp
from fight_count_world import (
    COUNT, HUNT, LOST, TOWN, WORK_S, counted, free_twin, kills, mixed, with_town,
)


@kills(1, 9)
@given(st.integers(0, 12), st.integers(1, 12), st.integers(1, 6))
@few(30)
def test_the_count_is_one_unit_per_completion_whatever_the_odds(p: int, t: int, n: int):
    r = counted(p, t)
    s = mixed(r)
    for k in range(1, n + 1):
        assert value(s, r, COUNT, k * WORK_S) == k * Q


@kills(1, 9)
def test_the_count_ignores_the_odds_while_the_losses_do_not():
    """Control: at p=0 every fight is lost and at p=100 against t=1 nearly none are, yet both count every completion."""
    always, rarely = counted(0, 5), counted(100, 1)
    assert loss_bp(0, 5) == 10_000 and loss_bp(100, 1) < 200
    a, b = mixed(always), mixed(rarely)
    assert value(a, always, LOST, 5 * WORK_S) == 5 * Q and value(b, rarely, LOST, 5 * WORK_S) < Q
    assert value(a, always, COUNT, 5 * WORK_S) == value(b, rarely, COUNT, 5 * WORK_S) == 5 * Q


@kills(1, 9)
@given(st.integers(0, 12), st.integers(1, 12), st.integers(1, 5))
@few(20)
def test_the_count_is_what_a_fight_free_card_adding_one_unit_makes(p: int, t: int, n: int):
    r = counted(p, t)
    twin = free_twin(r)
    for t_s in (n * WORK_S, n * WORK_S + 37):
        assert value(mixed(r), r, COUNT, t_s) // Q == value(mixed(twin), twin, COUNT, t_s) // Q


@kills(1, 9)
@given(st.integers(0, 12), st.integers(1, 12))
@few(20)
def test_a_tapped_trip_counts_one_when_it_lands_won_or_lost(p: int, t: int):
    r = counted(p, t)
    s = decide(new_save(r), r, 0, TapCard(HUNT))
    assert value(s, r, COUNT, WORK_S) == Q
    s = decide(advance(s, r, WORK_S), r, WORK_S, TapCard(HUNT))
    assert value(s, r, COUNT, 2 * WORK_S) == 2 * Q


@kills(10)
def test_a_card_with_no_fight_adds_to_the_count_in_its_outcome_and_the_two_sum():
    r = with_town(counted(0, 5))
    validate_rules(r)
    s = decide(new_save(r), r, 0, TapCard(HUNT))
    s = decide(advance(s, r, WORK_S), r, WORK_S, TapCard(TOWN))
    assert value(s, r, COUNT, WORK_S) == Q and value(s, r, COUNT, 2 * WORK_S) == 2 * Q
    assert value(s, r, LOST, 2 * WORK_S) == Q          # the town card is no fight: only the trip's loss


@kills(10)
def test_the_engine_accepts_any_amount_from_a_card_with_no_fight():
    for adds in (Q, 2 * Q, 3 * Q // 2):
        r = with_town(counted(), adds)
        validate_rules(r)
        s = decide(new_save(r), r, 0, TapCard(TOWN))
        assert value(s, r, COUNT, WORK_S) == adds
