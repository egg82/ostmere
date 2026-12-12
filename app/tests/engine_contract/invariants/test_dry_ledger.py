"""A paused runner's store line carries the level it resumes at (View ledger resumes_at), so a page can say what the pause
needs while the store holds some but not enough; nothing paused, nothing carried. It names each drain paused dry on it
with what the drain costs once it resumes (LedgerLine.paused), and reads starved while those drains, resumed, would run
it dry again (engine/design/, "Starved line")."""
from dataclasses import replace

from ashfall_app.engine import (
    BP, AtLeast, CardDef, CardShare, Flow, LaneDef, LaneId, LedgerLine, Mix, PausedDrain, Rules, Save, SaveMix, StoreDef,
    StoreValue, SwitchMix, TapCard, advance, decide, new_save, view,
)
from ashfall_app.engine.lookahead.forecast import forecast
from contract_gen import Q, card, card_id, make_rules, mix_id, store_id

X = store_id(0)
L = LaneId("l")
CUT = card_id(1)
REFILLING = 2000    # the drain has paused (at 900) and the store refills, short of its resume level


def test_a_paused_stores_line_names_the_level_it_resumes_at_until_the_pause_ends():
    rules = make_rules([StoreDef(X, 2 * Q, Q)], [card(0, 0, (Flow(X, 2000),), ()), card(1, 0, (), (Flow(X, 10_000),))])
    mix = Mix(mix_id(0), (CardShare(card_id(0), BP // 2), CardShare(card_id(1), BP // 2)))
    s = decide(decide(new_save(rules), rules, 0, SaveMix(mix)), rules, 0, SwitchMix(mix_id(0)))

    def resumes(at: int) -> int | None:
        a = advance(s, rules, at)
        return next(ln.resumes_at for ln in view(a, rules).ledger if ln.store == X)

    assert resumes(100) is None    # control: before the store runs dry nothing is paused
    assert resumes(900 + 100) == 2 * Q    # paused, the store partly refilled, not yet at its resume level
    assert resumes(4500) is None    # resumed


def _stall(need: int, *extra: CardDef) -> tuple[Rules, Save]:
    """Store x (cap 8, one item in) made by c0 at 2000 and drawn by c1 at 10000, each at half share: c1 runs x dry at 900
    and pauses until an hour of its cost (5 items), while c0, given c1's share, refills it at 2000. c2 waits on x
    holding `need` items: the shape of #941's stalled visit."""
    wait = CardDef(card_id(2), 60, cap=1, requires=(AtLeast(StoreValue(X), need * Q, need * Q),))
    rules = make_rules([StoreDef(X, 8 * Q, Q)],
                       [card(0, 0, (Flow(X, 2000),), ()), card(1, 0, (), (Flow(X, 10_000),)), wait, *extra])
    rules = replace(rules, lanes=(LaneDef(L),))
    mix = Mix(mix_id(0), (CardShare(card_id(0), BP // 2), CardShare(CUT, BP // 2)))
    return rules, decide(decide(new_save(rules), rules, 0, SaveMix(mix)), rules, 0, SwitchMix(mix_id(0)))


def _line(save: Save, rules: Rules) -> LedgerLine:
    return next(ln for ln in view(save, rules).ledger if ln.store == X)


def test_a_paused_drain_is_named_on_its_line_with_what_it_costs_once_it_resumes():
    rules, s = _stall(6)
    assert _line(advance(s, rules, 100), rules).paused == ()    # control: running, it is a contribution, not paused
    line = _line(advance(s, rules, REFILLING), rules)
    assert [c.runner for c in line.contributions] == [card_id(0)] and line.net_per_hour == 2000
    assert line.paused == (PausedDrain(CUT, -5000, 5 * Q),)    # its half share of 10000, not c0's gain; an hour of it


def test_a_store_its_paused_drain_would_run_dry_again_reads_starved_while_it_refills():
    rules, s = _stall(6)
    a = advance(s, rules, REFILLING)
    line = _line(a, rules)
    assert 0 < line.segment.start_value < 5 * Q and line.net_per_hour > 0 and not line.falling
    assert line.starved and not view(a, rules).all_covered    # resumed, c1 at -5000 against c0's 1000: dry again
    wait = next(c for c in view(a, rules).cards if c.card == card_id(2)).blocker
    assert wait is not None and wait.ready_at is not None    # under the rates now, x reaches 6 items
    assert line.paused[0].resume_at < 6 * Q    # but c1 resumes at 5 and draws x back down first
    empties = forecast(a, rules, a.time + 6 * 3600, (X,)).empties[X]
    assert empties[0] > wait.ready_at    # the engine's own forecast: x runs dry again, after the time it would have
    # reached 6, so the emptying alone does not contradict ready_at; the paused drain resuming below 6 does


def test_a_paused_drain_the_supply_now_covers_is_named_but_not_starved():
    """Control: a tap on another lane makes x at 10000 after the pause; resumed, c1 is covered."""
    rules, s = _stall(6, CardDef(card_id(3), 100_000, lane=L, makes=(Flow(X, 10_000),)))
    a = advance(decide(advance(s, rules, 1000), rules, 1000, TapCard(card_id(3))), rules, REFILLING)
    line = _line(a, rules)
    assert line.paused == (PausedDrain(CUT, -5000, 5 * Q),) and 0 < line.segment.start_value < 5 * Q
    assert not line.starved
