"""A tap, an entry of Next and a rule each give a build the player's hands for one step (SC23), and the hands are free between two."""
from dataclasses import replace
from fractions import Fraction
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.cardlife.stage_steps import steps
from ashfall_app.economy.settling.alike import Known
from ashfall_app.economy.state import CardShare, Queued, QueuedMix, QueuedTap, Rule, TapRule
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.engine.core.units import RATE_SCALE
from ashfall_app.game.actions import Action, RunMix, SaveMix, Send, SetQueue, SetRules, Why
from ashfall_app.game.api import advance, view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.show.desk import desk
from tests.economy.small import HOUR
from tests.game.taps.test_next_takes_all import HOLDS
from tests.game.taps.test_tap_a_build import MIX, SNARES, WOOD, did, hands, on, round_of, seen
from tests.game.taps.test_tap_a_build import made as builds
from tests.game.taps.test_tap_a_build import town as town
from tests.story.conftest import made as whole

__all__ = ["builds", "town", "whole"]
TRACK, FLOOR, WATCH, THEIRS = CardId("field_track"), CardId("larder_floor"), CardId("shovel_roofs"), MixId("theirs")


@pytest.fixture(scope="module")
def made(builds: Catalogue) -> Catalogue:
    """With an everyday job too whose one round is of several hours."""
    roofs = builds.cards[WATCH]
    work = tuple(replace(case, value=Fraction(6)) for case in roofs.work_hh)
    return replace(builds, cards={**builds.cards, WATCH: replace(roofs, when=ALWAYS, needs={}, inputs=(), work_hh=work)})


def next_end(save: Save) -> int:
    step = save.economy.days[PLAYER].step
    assert step
    return step[1]


def hours(made: Catalogue, card: CardId) -> Fraction:
    return Fraction(made.cards[card].work_hh[0].value)


def a_step(made: Catalogue, card: CardId) -> Fraction:
    """Thousandths of a hand-second."""
    return hours(made, card) * HOUR * RATE_SCALE / steps(hours(made, card))


def done(save: Save, card: CardId) -> int:
    state = state_of(save.economy, card)
    return state.work.start_value if state.work else 0


def freed(save: Save, made: Catalogue, every: int = 60) -> Save:
    """On until the hands have left what they are on."""
    was = hands(save)
    for _ in range(0, 90 * 60, every):
        save = on(save, made, every)
        if hands(save) != was:
            return save
    raise AssertionError("they never left it")


def at_notch(save: Save, made: Catalogue, card: CardId, n: int) -> bool:
    """So many steps of it are done, and no more than others there do in a minute."""
    return 0 <= done(save, card) - n * a_step(made, card) < 240 * RATE_SCALE


@pytest.mark.parametrize("card", (TRACK, FLOOR, WATCH))
def test_a_tap_is_one_step_and_the_mix_goes_on(town: Save, made: Catalogue, card: CardId) -> None:
    assert steps(hours(made, card)) > 2
    every = 300 if card == WATCH else 60
    first = freed(did(town, made, Send(card, ())), made, every)
    assert at_notch(first, made, card, 1) and hands(first) is None and state_of(first.economy, card).stage == state_of(town.economy, card).stage
    assert view(first, made).days[0].running == MIX
    second = freed(did(first, made, Send(card, ())), made, every)
    assert at_notch(second, made, card, 2)


def test_under_a_tenth_of_a_step_goes_with_the_next(town: Save, made: Catalogue) -> None:
    begun = did(town, made, Send(TRACK, ()))
    state, step = state_of(begun.economy, TRACK), a_step(made, TRACK)
    assert state.work

    def left(part: Fraction) -> int:
        assert state.work
        there = replace(state, work=replace(state.work, start_value=int(step * (1 - part))))
        day = replace(begun.economy.days[PLAYER], tap=None, step=None)
        save = replace(begun, economy=replace(begun.economy, cards={**begun.economy.cards, TRACK: there}, days={**begun.economy.days, PLAYER: day},
                                              orders=replace(begun.economy.orders, queue=())))
        return done(freed(did(save, made, Send(TRACK, ())), made), TRACK)
    assert left(Fraction(2, 10)) < step * Fraction(11, 10) and 2 * step <= left(Fraction(1, 20)) < step * Fraction(21, 10)


@pytest.mark.parametrize("card", (TRACK, WATCH))
def test_an_entry_goes_on_step_by_step_and_a_rule_has_its_turn_between(town: Save, made: Catalogue, card: CardId) -> None:
    listed = did(town, made, SetQueue((QueuedTap(card, times=2),)))
    assert hands(listed) == card
    ruled = on(did(listed, made, SetRules(PLAYER, (TapRule(HOLDS, FLOOR),))), made, 60)
    assert hands(ruled) == card, "the step that Next started is finished first"
    later = freed(ruled, made, 300 if card == WATCH else 60)
    assert hands(later) == FLOOR and at_notch(later, made, card, 1)
    assert later.economy.orders.queue == (QueuedTap(card),)
    freely = on(listed, made, int(a_step(made, card) * Fraction(3, 2) / RATE_SCALE))
    assert hands(freely) == card and done(freely, card) > a_step(made, card) * Fraction(5, 4)


def others(save: Save, made: Catalogue, card: CardId) -> Save:
    return did(did(save, made, SaveMix(THEIRS, (CardShare(card, 10_000),), "t")), made, RunMix(PersonId("lucy"), THEIRS))


def test_everybodys_hands_bring_the_notch_nearer(town: Save, made: Catalogue) -> None:
    alone, helped = (freed(did(at, made, Send(FLOOR, ())), made) for at in (town, others(town, made, FLOOR)))
    assert helped.economy.time < alone.economy.time and done(helped, FLOOR) >= a_step(made, FLOOR)


NEXT: tuple[Queued, ...] = (QueuedTap(TRACK), QueuedTap(FLOOR))
RULES: tuple[Rule, ...] = (TapRule(HOLDS, TRACK),)
WAYS: dict[str, tuple[Action, ...]] = {"tap": (Send(TRACK, ()),), "next": (SetQueue(NEXT),), "rule": (SetRules(PLAYER, RULES),),
                                      "all": (Send(FLOOR, ()), SetQueue(NEXT), SetRules(PLAYER, RULES)), "round": (Send(WATCH, ()), SetQueue(NEXT))}


@pytest.fixture(scope="module", params=[("tap", False), ("next", True), ("rule", True), ("all", True), ("round", False)], ids=lambda way: way[0])
def begun(town: Save, made: Catalogue, request: pytest.FixtureRequest) -> Save:
    """Builds under way in each of the ways, with somebody else on one of them or not."""
    way, helped = request.param
    return reduce(lambda at, action: did(at, made, action), WAYS[way], others(town, made, TRACK) if helped else town)


@pytest.mark.parametrize("part", range(3))
def test_one_long_absence_and_thirty_short_ones_give_one_town(begun: Save, made: Catalogue, part: int) -> None:
    lasts = HOUR + 17
    many = start = on(begun, made, part * lasts)
    one = on(begun, made, (part + 1) * lasts)
    for n in range(1, 11):
        many = advance(many, made, start.economy.time + lasts * n // 10).save
    assert many.economy == one.economy
    assert sum(done(one, c) for c in (TRACK, FLOOR, WATCH)) > 0 or state_of(one.economy, FLOOR).stage


def test_a_town_saved_with_no_step_goes_on_to_the_next_notch(town: Save, made: Catalogue) -> None:
    half = on(did(town, made, Send(TRACK, ())), made, 60)
    step = f'"step":["{TRACK}",{next_end(half)}]'
    text = encode(half)
    assert text.count(step) == 1
    old = decode(text.replace("," + step, ""))
    assert old.economy.days[PLAYER].step is None
    assert freed(old, made).economy == freed(half, made).economy


def test_a_town_is_never_taken_for_one_with_another_step(town: Save, made: Catalogue) -> None:
    """Nor for one whose own step is done, while the hands are still on it."""
    at = desk(on(did(town, made, Send(TRACK, ())), made, 60), made, Seam()).at
    economy, day, state = at.town.economy, at.town.economy.days[PLAYER], state_of(at.town.economy, TRACK)
    assert day.step and state.work
    known = Known(at.town.facts.stands, {}, ((economy, at),))

    def worked(done: int) -> bool:
        assert state.work
        there = replace(state, work=replace(state.work, start_value=done))
        return known.like(replace(economy, cards={**economy.cards, TRACK: there}))
    assert known.like(economy) and worked(day.step[1] - 1) and not worked(day.step[1])
    assert not known.like(replace(economy, days={**economy.days, PLAYER: replace(day, step=(TRACK, day.step[1] + 1))}))


@pytest.mark.parametrize("busy", (TRACK, WATCH, SNARES))
def test_a_step_and_a_round_are_finished_before_any_other_tap(town: Save, made: Catalogue, busy: CardId) -> None:
    save = on(did(town, made, round_of(town, SNARES) if busy == SNARES else Send(busy, ())), made, 60)
    for action, card in ((Send(FLOOR, ()), FLOOR), (round_of(save, WOOD), WOOD)):
        lacks, after = seen(save, made, card).lacks, did(save, made, action)
        assert lacks and lacks.why is Why.BUSY and lacks.card == busy
        assert hands(after) == busy and [e.card for e in after.economy.orders.queue if not isinstance(e, QueuedMix)] == [busy, card]
    assert seen(save, made, FLOOR).may_queue and hands(did(save, made, SetQueue((*save.economy.orders.queue, QueuedTap(FLOOR))))) == busy


def test_a_round_of_the_slowest_line_is_a_quarter_of_its_thing_in_an_hour(town: Save, made: Catalogue) -> None:
    poles = CardId("fell_long_poles")
    line = replace(made.cards[poles], when=ALWAYS, needs={})
    assert line.standing and line.standing.makes[0][1] == Fraction(1, 4)
    of = replace(made, cards={**made.cards, poles: line})
    run = did(town, of, round_of(town, poles))
    ready, store = seen(run, of, poles).ready_at, line.standing.makes[0][0]
    assert ready is not None and ready - run.economy.time <= HOUR
    assert hands(on(run, of, ready - run.economy.time)) is None
    assert abs(dict(seen(run, of, poles).makes)[store] - ONE // 4) <= 1


def test_the_view_has_the_steps_and_what_the_next_tap_and_the_rest_take(town: Save, made: Catalogue) -> None:
    before = seen(town, made, TRACK)
    helped = seen(others(town, made, TRACK), made, TRACK)
    assert before.steps == steps(hours(made, TRACK)) and before.steps and before.tap_takes and before.rest_takes
    assert (helped.steps, helped.tap_takes, helped.rest_takes) == (before.steps, before.tap_takes, before.rest_takes), "the player alone"
    assert abs(before.tap_takes * before.steps - before.rest_takes) < before.steps
    begun = did(town, made, Send(TRACK, ()))
    now = seen(begun, made, TRACK)
    assert now.tap_takes is None and now.steps == before.steps and now.rest_takes == before.rest_takes
    end = town.economy.time + before.tap_takes
    assert seen(begun, made, FLOOR).opens_at == end
    assert hands(advance(begun, made, end - 1).save) == TRACK and hands(advance(begun, made, end).save) is None
    after = seen(advance(begun, made, end).save, made, TRACK)
    assert after.rest_takes and abs(after.rest_takes + before.tap_takes - before.rest_takes) <= 1
    assert (seen(town, made, WOOD).steps, seen(town, made, WOOD).rest_takes) == (None, None)


def test_a_rule_names_a_build_until_it_is_over_and_then_says_so(town: Save, made: Catalogue) -> None:
    ruled = did(town, made, SetRules(PLAYER, (TapRule(HOLDS, FLOOR),)))
    assert hands(ruled) == FLOOR and view(ruled, made).days[0].jobs_over == ()
    paid = {s: amount_in(ruled.economy, s) for case in made.cards[FLOOR].inputs for s in case.value}
    assert all(amount_in(town.economy, s) > n for s, n in paid.items())
    third = on(ruled, made, 1500)
    assert hands(third) == FLOOR and state_of(third.economy, FLOOR).stage == 0 and paid == {s: amount_in(third.economy, s) for s in paid}
    end = on(third, made, 3 * HOUR)
    assert hands(end) is None and state_of(end.economy, FLOOR).stage == made.cards[FLOOR].stages
    assert view(end, made).days[0].jobs_over == (0,) and view(end, made).days[0].running == MIX
