"""A walk (walks.py) gives the save a fresh advance gives, whatever order its times are asked in, and a second read of
the same save is served from the first."""
from ashfall_app.engine import BP, CardShare, Mix, MixId, SaveMix, SwitchMix, advance, decide, new_save
from tests.banked.chapter import GATHER, HOUR, TRIP, rules
from tests.daythree.counters.walks import STRIDE_S, walk


def started():
    r = rules(fights=True)
    mix = Mix(MixId("m"), (CardShare(GATHER, BP // 2), CardShare(TRIP, BP // 2)))
    s = decide(decide(new_save(r), r, HOUR, SaveMix(mix)), r, HOUR, SwitchMix(mix.id))
    return s, r


def test_a_walk_gives_what_a_fresh_advance_gives_in_any_order():
    s, r = started()
    w = walk(s, r)
    for t in (s.time + 7 * HOUR + 11, s.time + STRIDE_S, s.time + 3 * HOUR, s.time + 20 * HOUR, s.time + 2 * STRIDE_S + 5):
        assert w.at(t) == advance(s, r, t)


def test_a_second_read_of_the_same_save_reuses_its_walk():
    s, r = started()
    first = walk(s, r).at(s.time + 5 * HOUR)
    assert walk(s, r).at(s.time + 5 * HOUR) is first
