"""The bar of somebody's day (EN53): every claim on it, what each line gets, what is idle, and what fails first."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CardTarget, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, PersonId, StateId
from ashfall_app.economy.hands.bar import DayBar
from ashfall_app.economy.steps import day_bar
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.segments import Segment
from tests.economy.hands.test_claims import ANN, BO, CAPS, CUT, DIG, ME, charged, set_to, takes
from tests.economy.small import Played, card, counted, line, rate, small, went
from tests.economy.towns import holding

SAW = line("saw", {"plank": 2}, {"wood": 1})
type Parts = list[tuple[str, Fraction]]


def town(*effects: tuple[str, int, str | None], cards: tuple[Card, ...] = (CUT, DIG, SAW)) -> Catalogue:
    """Each claim on the player's day in hundredths, with the card it is worked on."""
    claims = (takes(name, n, "percent", ME, within=(CardTarget(CardId(on)),) if on else ()) for name, n, on in effects)
    return small(*CAPS, *claims, cards=cards, stores=("wood", "stone", "meals", "plank"), mouths=2, counts=("bar_full",))


def bar(loop: Played, who: PersonId = PLAYER) -> DayBar:
    found = day_bar(loop.economy, loop.plan.catalogue, loop.live, who)
    assert found is not None
    assert sum((c.gets for c in found.claims), Fraction(0)) + sum(found.lines.values(), Fraction(0)) + found.idle == 1
    assert min((found.idle, *found.lines.values(), *(c.gets for c in found.claims))) >= 0
    return found


def claimed(of: DayBar) -> Parts:
    return [(c.source, c.gets * 100) for c in of.claims]


def lines(of: DayBar) -> dict[str, Fraction]:
    return {c: n * 100 for c, n in of.lines.items()}


def test_claims_just_over_the_whole_say_what_fails_and_set_the_state() -> None:
    loop = set_to(town(("a", 60, None), ("b", 41, None)), dig=10_000)
    full = bar(loop)
    assert (claimed(full), lines(full), full.idle) == ([("a", 60), ("b", 40)], {}, 0)
    assert [(c.source, c.short) for c in full.fails] == [("b", Fraction(1, 100))]
    assert counted(loop, "bar_full") is True


def test_claims_that_come_to_the_whole_fail_nothing() -> None:
    loop = set_to(town(("a", 60, None), ("b", 40, None)), dig=10_000)
    assert claimed(bar(loop)) == [("a", 60), ("b", 40)] and bar(loop).fails == ()
    assert counted(loop, "bar_full") is False


def test_a_claim_with_no_room_at_all_is_in_the_bar_and_the_last_fails_first() -> None:
    full = bar(set_to(town(("a", 70, None), ("b", 40, None), ("c", 10, "cut")), dig=10_000))
    assert claimed(full) == [("a", 70), ("b", 30), ("c", 0)]
    assert [(c.source, c.short * 100) for c in full.fails] == [("c", 10), ("b", 10)]


def test_a_claim_worked_on_a_card_is_counted_once() -> None:
    """The line is what the player gives the card on top."""
    found = bar(set_to(town(("a", 25, "cut"), ("b", 10, None)), cut=4000, dig=3000))
    assert (claimed(found), lines(found), found.idle * 100) == ([("a", 25), ("b", 10)], {"cut": 15, "dig": 30}, 20)


def test_hands_that_a_store_holds_back_are_idle_and_their_line_stays() -> None:
    """Nobody cuts any wood for the saw, and nothing else in the mix can take its hands."""
    loop = set_to(town(("a", 25, None), ("b", 5, "saw"), cards=(SAW,)), saw=5000)
    found = bar(loop)
    assert (claimed(found), lines(found), found.idle * 100) == ([("a", 25), ("b", 0)], {"saw": 0}, 75)
    assert found.fails == () and counted(loop, "bar_full") is False
    assert lines(bar(set_to(town(cards=(SAW,)), saw=5000))) == {"saw": 0}


def test_hours_that_are_worked_off_wait_and_never_fail() -> None:
    made = town(("a", 25, None))
    loop = charged(charged(set_to(made, dig=10_000), takes("x", 25, "percent", ME, Per.ONCE)), takes("y", 25, "percent", ME, Per.ONCE))
    found = bar(loop)
    assert [(c.source, c.gets * 100, c.owed) for c in found.claims] == [("a", 25, None), ("x", 75, 0), ("y", 0, 1)]
    assert found.fails == () and counted(loop, "bar_full") is False


def test_everybody_has_a_bar_and_a_full_one_of_theirs_is_not_the_players() -> None:
    made = town()
    over = replace(made, effects={**made.effects, **{e.id: e for e in (
        takes("hers", 80, "percent", PersonTarget(ANN)), rate("all", On.NEED, "hand_hours", 12, Per.DAY, unit="hand_hours"))}})
    loop = set_to(over)
    assert claimed(bar(loop, ANN)) == [("hers", 80), ("all", 20)] and [c.source for c in bar(loop, ANN).fails] == ["all"]
    his = bar(loop, BO)
    assert claimed(his) == [("all", 25)] and sum(his.lines.values()) == Fraction(3, 4)
    assert bar(loop).idle == 1 and counted(loop, "bar_full") is False
    assert day_bar(loop.economy, over, loop.live, PersonId("nobody")) is None


def test_whoever_is_out_or_on_one_stage_all_day_has_that_alone() -> None:
    made = town(("a", 25, None), cards=(CUT, DIG, SAW, replace(card("walk"), work_hh=(Case(ALWAYS, Fraction(9)),))))
    walk, loop = CardId("walk"), set_to(made, dig=10_000)
    for state, who in ((CardState(work=Segment(0, 0, 0), ends=9000, whole_day=True), PLAYER),
                       (CardState(work=Segment(0, 0, 0), ends=9000, trip=Trip((ANN,), (), 0, 9000, {})), ANN)):
        loop.economy = replace(loop.economy, cards={walk: state})
        assert bar(loop, who) == DayBar((), {walk: Fraction(1)}, Fraction(0))


def test_the_state_stays_once_a_claim_has_failed() -> None:
    """It is set the first time (iii-3/states)."""
    loop = set_to(town(("a", 60, None), ("b", 41, None)), dig=10_000)
    economy = went(loop, 1).economy
    later = Played(replace(economy, stores=holding(1, wood=0).stores), town(("a", 60, None)), loop.given)
    assert bar(later).fails == () and counted(later, "bar_full") is True


@pytest.mark.parametrize("name", ["i-5/r_stones", "i-6/r_working"])
def test_the_real_claims_are_on_the_players_bar(made: Catalogue, name: str) -> None:
    claim = next(e for e in made.effects.values() if e.id == name)
    assert StateId("bar_full") in made.states
    small_town = replace(town(), effects={claim.id: replace(claim, when=ALWAYS)})
    assert [c.source for c in bar(set_to(small_town, dig=10_000)).claims] == [name]
