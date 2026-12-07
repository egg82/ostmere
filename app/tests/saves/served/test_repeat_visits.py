"""The visit window of the hand-taps offer (contract/time/repeats.txt, "Repeats"; saves/repeats.py visit_taps): a hands
card tapped on enough of the player's last visits, a visit being a run of decisions no further apart than the gap."""
from dataclasses import replace

from ashfall_app import engine as e
from ashfall_app.saves.repeats import Logged, RepeatRules, count, visit_taps
from tests.saves.served.test_repeats import A, B, C, HANDS, M0, MIXES, played

HOURS = 3 * 3600
R = RepeatRules(hand_taps=5, hand_taps_within_s=900, switches=3, switches_within_s=86400,
                visit_taps=4, visits=5, visit_gap_s=1800)


def visits(card_per_visit: list[e.CardId], taps_each: int = 1) -> list[Logged]:
    """The mix of A running, then one visit per entry: that card tapped `taps_each` times 30 s apart, hours after the
    last visit."""
    steps: list[tuple[int, e.Verb]] = [(0, MIXES[0]), (0, e.SwitchMix(M0))]
    for card in card_per_visit:
        steps += [(HOURS if i == 0 else 30, e.TapCard(card)) for i in range(taps_each)]
    _, log = played(steps)
    assert len(log) == 2 + len(card_per_visit) * taps_each   # control: the engine took every decision
    return log


def seen(log: list[Logged], r: RepeatRules = R):
    return visit_taps(reversed(log), HANDS, r)


def test_a_card_tapped_once_on_four_of_five_visits_is_offered():
    log = visits([B, B, A, B, B])
    assert seen(log) == ((B, 4),)
    assert count(log, log[-1].at, HANDS, R).taps == ()   # no five in fifteen minutes: this is the second window


def test_three_of_five_visits_is_not_enough():
    assert seen(visits([B, A, B, A, B])) == ()


def test_a_card_in_the_running_mix_is_not_offered():
    assert seen(visits([A, A, A, A, A])) == ()


def test_taps_inside_one_visit_count_as_one_visit():
    assert seen(visits([B, A, A, A, A], taps_each=6)) == ()
    log = visits([B, B, B, B, A], taps_each=2)
    assert seen(log) == ((B, 4),)


def test_only_the_last_visits_count():
    assert seen(visits([B, B, B, A, A, A])) == ()   # the three older visits are out of the five
    assert seen(visits([B, B, A, B, B, B])) == ((B, 4),)


def test_a_card_tapped_across_visits_is_listed_with_its_visit_count_and_others_are_not():
    log = visits([B, C, B, C, B, B])   # the last five: C B C B B
    assert seen(log) == ()
    assert seen(log, replace(R, visit_taps=3)) == ((B, 3),)
    assert seen(log, replace(R, visit_taps=2)) == ((C, 2), (B, 3))   # in the order each was first tapped


def test_the_five_in_fifteen_minutes_window_still_works():
    steps: list[tuple[int, e.Verb]] = [(0, MIXES[0]), (0, e.SwitchMix(M0)), *[(30, e.TapCard(B)) for _ in range(5)]]
    _, log = played(steps)
    assert count(log, log[-1].at, HANDS, R).taps == ((B, 5),)
