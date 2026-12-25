"""EN45: off their feet, then off named work, for the days on the card. And answer 393, those who aren't coming back."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Sets, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.checks import hurt as hurt_problems
from ashfall_app.design.conditions import Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.effects import CardTarget, Do, Effect, On, PersonTarget, Per, StateTarget
from ashfall_app.design.parts.kept import Laid
from ashfall_app.design.ids import EffectId, PersonId, StateId
from ashfall_app.economy.cardlife.hurts import DOWN
from ashfall_app.economy.cardlife.parties import Cant, Why, party_now
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.steps import LightCame
from ashfall_app.economy.hands.pace import fit
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import apply, dawn
from tests.economy.cardlife.test_parties import OTHER, WALK, A, B, town, walk
from tests.economy.small import DAY, HOUR, OPEN, Played, line, small, through
from tests.economy.towns import facts_of, holding

HURT: dict[Name, Value] = {**OPEN, (Fact.STATE, "davy_limp"): True}
NOON = DAY // 2


def days(name: str, amount: int, *off: CardTarget, op: Do = Do.SET, hurt: Laid | None = None, clears: str | None = None,
         unit: str = "days") -> Effect:
    """As the sheets mark them: a rate is a `work` one where it names cards, unless it says otherwise."""
    return Effect(EffectId(name), On.TIME, name, op, Fraction(amount), Per.ONCE, None, (PersonTarget(A),), when=Atom(Fact.STATE, "davy_limp"),
                  within=off, unit=unit, hurt=hurt or (Laid.WORK if off else Laid.BED), clears=None if clears is None else StateId(clears))


MADE = small(days("down", 2), days("after", 3, CardTarget(WALK)), cards=(walk(), walk("other")), mouths=2)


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
    made = small(days("after", 3, CardTarget(saw.id)), cards=(saw, sew), mouths=2)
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


def told(loop: Played, to: int) -> list[Sets]:
    """What the loop hands the story on its way to `to`."""
    out: list[Sets] = []
    while loop.run(to) is not None or loop.sets:
        out += loop.sets
        loop.put()
    return out


def test_days_count_only_where_the_rate_says_it_is_a_hurt() -> None:
    plain = replace(days("down", 2), hurt=None)
    assert not on(holding(), DAY, looks=True, made=small(plain, cards=(walk(),), mouths=2)).hurts


def test_work_days_with_no_card_to_keep_them_from_still_start_once_they_are_up() -> None:
    made = small(days("down", 2), days("after", 3, hurt=Laid.WORK), cards=(walk(),), mouths=2)
    hurt, = on(holding(), HOUR, looks=True, made=made).hurts
    assert (hurt.work, hurt.work_until - hurt.bed_until, hurt.up) == ("after", 3 * DAY, False)


@pytest.mark.parametrize(("unit", "amount", "over"), [("days", 3, 5), ("weeks", 1, 9)])
def test_what_a_hurt_clears_ends_when_its_days_are_over_and_not_before(unit: str, amount: int, over: int) -> None:
    """Ruling 410: `of` the person, once, and `clears` the flag. Two days in bed come first."""
    made = small(days("down", 2), days("after", amount, CardTarget(WALK), clears="a_cant", unit=unit), cards=(walk(),), counts=("a_cant",), mouths=2)
    economy = on(holding(), (over - 1) * DAY, looks=True, made=made)
    hurt, = economy.hurts
    loop = town(economy, made, HURT)
    assert told(loop, hurt.work_until - 1) == [] and loop.economy.hurts
    assert told(loop, hurt.work_until) == [{StateId("a_cant"): SetTo(None)}] and not loop.economy.hurts


def test_what_a_hurt_clears_is_told_at_the_visit_that_gets_them_up_after_its_days_went_by() -> None:
    made = small(days("down", 2), days("after", 3, CardTarget(WALK), clears="a_cant"), cards=(walk(),), counts=("a_cant",), mouths=2)
    away = on(holding(), 9 * DAY, looks=False, made=made)
    assert [h.up for h in away.hurts] == [False]
    loop = town(seen(away, made), made, HURT)
    assert told(loop, loop.economy.time) == [{StateId("a_cant"): SetTo(None)}] and not loop.economy.hurts


def test_every_hurt_on_the_sheets_is_a_number_of_days_for_somebody(made: Catalogue) -> None:
    assert len(made.hurts) == 23
    for rate in made.hurts:
        assert rate.unit in ("days", "weeks") and rate.per is Per.ONCE and isinstance(rate.amount, Fraction) and rate.reaches, rate.id
    assert all(state in made.states for state in DOWN) and OTHER not in made.cards


def test_no_hurt_on_the_sheets_is_of_a_flag(made: Catalogue) -> None:
    """Ruling 429. The six that were lay up whom they name."""
    six = {"ii-2/r_cant_john": "john", "ii-2/r_cant_martin": "martin", "ii-2/r_cant_elizabeth": "elizabeth", "ii-2/r_cant_edith": "edith",
           "ii-4/r_oliver_weeks": "oliver", "ii-4/r_ulric_weeks": "ulric"}
    for name, who in six.items():
        rate = made.effects[EffectId(name)]
        assert (rate.reaches, rate.clears) == ((PersonTarget(PersonId(who)),), f"{who}_cant") and rate.hurt
    assert not list(hurt_problems(made))
    stray = replace(made.effects[EffectId("ii-2/r_cant_john")], id=EffectId("ii-2/r_new"), reaches=(StateTarget(StateId("john_cant")),))
    assert list(hurt_problems(replace(made, effects={**made.effects, stray.id: stray}))) == ["ii-2/r_new: a hurt is of a person, not of a flag"]
