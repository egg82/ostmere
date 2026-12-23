"""EN45: off their feet, then off named work, for the days on the card. And answer 393, those who aren't coming back."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.effects import CardTarget, Do, Effect, On, PersonTarget, Per
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.economy.cardlife.hurts import DOWN, HURTS
from ashfall_app.economy.cardlife.parties import Cant, Why, party_now
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.steps import LightCame
from ashfall_app.economy.hands.people import fit, hands_now
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import apply, dawn
from tests.economy.cardlife.test_parties import OTHER, WALK, A, B, town, walk
from tests.economy.small import DAY, HOUR, OPEN, Played, line, small, through
from tests.economy.towns import facts_of, holding

HURT: dict[Name, Value] = {**OPEN, (Fact.STATE, "davy_limp"): True}
NOON = DAY // 2


def days(name: str, amount: int, *off: CardTarget, op: Do = Do.SET) -> Effect:
    return Effect(EffectId(name), On.TIME, name, op, Fraction(amount), Per.ONCE, None, (PersonTarget(A),), when=Atom(Fact.STATE, "davy_limp"),
                  within=off, unit="days")


MADE = small(days("iii-1/r_davy_down", 2), days("iii-1/r_davy_after", 3, CardTarget(WALK)), cards=(walk(), walk("other")), mouths=2)


def on(economy: Economy, to: int, looks: bool, made: Catalogue = MADE, stops: tuple[int, ...] = ()) -> Economy:
    """Through every dawn up to `to`, with a visit at each or with none."""
    for stop in sorted({*stops, *range(DAY, to + 1, DAY), to}):
        if stop <= economy.time:
            continue
        loop = town(economy, made, HURT)
        through(loop, stop)
        economy = loop.economy
        if stop % DAY == 0:
            economy = dawn(economy, made, facts_of(made, HURT), frozenset(), 1).economy
            economy = seen(economy, made) if looks else economy
    return economy


def seen(economy: Economy, made: Catalogue = MADE) -> Economy:
    return apply(economy, made, facts_of(made, HURT), (LightCame(),)).economy


def why(economy: Economy, card: int) -> Why | None:
    now = town(economy, MADE, HURT).now().town
    return next((c.why for c in party_now(now, tuple(MADE.cards.values())[card]).cant if c.person == A), None)


def able(economy: Economy) -> bool:
    return bool(fit(town(economy, MADE, HURT).now().town, A))


def test_off_their_feet_then_off_named_work_for_the_days_on_the_card() -> None:
    for day, up, walks in ((1, False, False), (2, True, False), (4, True, False), (5, True, True)):
        economy = on(holding(), day * DAY, looks=True)
        assert (able(economy), why(economy, 1) is None, why(economy, 0) is None) == (up, up, walks), day


def test_a_hurt_due_to_end_while_the_player_is_away_keeps_the_last_day_in_bed_for_the_visit() -> None:
    away = on(holding(), 4 * DAY, looks=False)
    assert not able(away) and why(away, 1) is Why.HURT
    back = seen(away)
    assert able(back) and why(back, 1) is None and why(back, 0) is Why.HURT, "the days off the walk went by meanwhile"
    assert why(on(back, 5 * DAY, looks=False), 0) is None, "and end at a dawn, with nobody looking"
    long = seen(on(holding(), 9 * DAY, looks=False))
    assert able(long) and not long.hurts, "all of it healed but the last of the bed"


def test_a_hurt_comes_once_and_ends_the_same_wherever_the_span_is_cut() -> None:
    whole = on(holding(NOON), 9 * DAY, looks=True)
    assert not whole.hurts, "what hurt them still holds, and lays them up no more"
    for stops in ((NOON + HOUR,), (DAY + 5 * HOUR, 2 * DAY + 1), tuple(range(NOON, 3 * DAY, 7 * HOUR))):
        assert on(holding(NOON), 3 * DAY, False, stops=stops) == on(holding(NOON), 3 * DAY, False)


def test_the_hours_of_the_card_a_hurt_keeps_them_from_go_to_the_rest() -> None:
    saw, sew = line("saw", {"wood": 1}), line("sew", {"cord": 1})
    made = small(days("iii-1/r_davy_after", 3, CardTarget(saw.id)), cards=(saw, sew), mouths=2)
    workers = hands_now(town(holding(), made, HURT).now().town)
    assert all(saw.id in plan for w in workers for plan in w.plans), "nobody is hurt yet"
    loop = town(holding(), made, HURT)
    through(loop, HOUR)
    plans = {who: w.plans for w in hands_now(loop.now().town) for who, _ in w.people if who in (A, B)}
    assert plans == {A: ({sew.id: Fraction(1)},), B: ({saw.id: Fraction(1, 2), sew.id: Fraction(1, 2)},)}


@pytest.mark.parametrize("state", DOWN)
def test_whoever_a_state_says_is_down_has_no_hours(state: StateId) -> None:
    made = small(counts=(state,), cards=(walk(),), mouths=2)
    loop = Played(holding(), made, {**OPEN, (Fact.STATE, state): "m0"})
    now = loop.now().town
    now = replace(now, facts=facts_of(made, {**OPEN, (Fact.STATE, state): "m0"}))
    assert not fit(now, A) and fit(now, B)


def test_the_dead_leave_their_place_empty_and_the_hurt_are_waited_for() -> None:
    here = Atom(Fact.STATE, "a_is", Op.IS, "town")
    for least, value, goes in ((1, "dead", True), (1, "hollowed", True), (1, "gone", True), (2, "dead", False), (1, "hurt", False), (1, "post", False)):
        made = small(cards=(only := walk(least=least),), mouths=2)
        made = replace(made, people={**made.people, A: (Case(here, True),)})
        loop = town(send(holding(), WALK, (A, B)), made, {**OPEN, (Fact.STATE, "a_is"): value})
        lost = value in ("dead", "hollowed", "gone")
        assert party_now(loop.now().town, only).missing == (() if lost else (Cant(A, Why.GONE),))
        assert loop.run(HOUR) is None
        trip = state_of(loop.economy, WALK).trip
        assert (trip and trip.people) == ((B,) if goes else None), (least, value)
    alone = town(send(holding(), WALK, (A,)), made, {**OPEN, (Fact.STATE, "a_is"): "dead"})
    assert alone.run(HOUR) is None and not state_of(alone.economy, WALK).trip


def test_every_hurt_on_the_sheets_is_a_number_of_days_for_somebody(made: Catalogue) -> None:
    for name in HURTS:
        rate = made.effects[name]
        assert rate.unit == "days" and rate.per is Per.ONCE and isinstance(rate.amount, Fraction) and rate.reaches, name
    assert all(state in made.states for state in DOWN) and OTHER not in made.cards
