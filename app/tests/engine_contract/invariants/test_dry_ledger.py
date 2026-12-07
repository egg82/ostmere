"""A paused runner's store line carries the level it resumes at (View ledger resumes_at), so a page can say what the pause
needs while the store holds some but not enough; nothing paused, nothing carried."""
from ashfall_app.engine import BP, CardShare, Flow, Mix, SaveMix, StoreDef, SwitchMix, advance, decide, new_save, view
from contract_gen import Q, card, card_id, make_rules, mix_id, store_id

X = store_id(0)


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
