"""The jobs that wait while a flag holds (`waits` of states.jsonl), and `night_now`: i-3's shut_in over the real sheets."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.checks import holding_back
from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import PLAYER, BeatId, StateId, StretchId
from ashfall_app.economy.hands.days import AmountMark, Day, OnStore, QueuedRun, QueuedTap, TapRule
from ashfall_app.economy.hands.mixes import runs
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Action, Refusal, Send, SetQueue, SetRules
from ashfall_app.game.doing import Given, do
from ashfall_app.game.going import go
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.whole import shown
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.game.joined import start, with_mix
from tests.story.conftest import made

__all__ = ["made"]

SHUT_IN = StateId("shut_in")
WORD = "state:waits_wolves"
CUT, ROOTS, BUILD = CardId("cut_wood"), CardId("dig_roots"), CardId("high_fires")
SPAN = HOUR // 6
"""To dusk, and then as long again in the dark: short enough that no store fills."""


def pinned(made: Catalogue) -> Save:
    """By day the town is open and from dusk, an hour on, the pack shuts it in."""
    save = start(made, meals=900, dry_wood=40)
    story = replace(save.story, opened=save.story.opened | {StretchId(f"i-{n}") for n in range(4)},
                    seen={**save.story.seen, BeatId("WA2_last"): Since(0, 0)})
    return replace(save, story=story, calendar=replace(save.calendar, days=2), economy=replace(save.economy, dusk=SPAN))


def holding(made: Catalogue, *cards: CardId) -> Catalogue:
    """The same sheets, with these jobs as the ones that shut_in holds."""
    return replace(made, states={**made.states, SHUT_IN: replace(made.states[SHUT_IN], waits=cards)})


def on(save: Save, made: Catalogue, time: int) -> Save:
    return go(save, made, time, Seam()).save


def done(save: Save, made: Catalogue, action: Action) -> Save:
    got = do(save, made, action, Seam())
    assert isinstance(got, Given), got
    return got.save


def night(save: Save, made: Catalogue) -> Save:
    return on(save, made, save.economy.dusk)


def got(save: Save, store: str) -> int:
    return amount_in(save.economy, StoreId(store))


def tapped(save: Save) -> CardId | None:
    return save.economy.days.get(PLAYER, Day(None)).tap


def hands_on(save: Save, made: Catalogue) -> CardId | None:
    """The line that a tap or a rule has all of the player's hands on."""
    return runs(Seam().town(save.economy, made, facts_of(save, made, Seam())), PLAYER).card
def holds(save: Save, made: Catalogue, state: str) -> object:
    return facts_of(save, made, Seam()).value((Fact.STATE, state))


def at(save: Save, made: Catalogue, time: int) -> Save:
    return replace(save, economy=replace(save.economy, time=time))


def test_it_is_night_from_dusk(made: Catalogue) -> None:
    save = start(made)

    assert [bool(holds(at(save, made, t), made, "night_now")) for t in (save.economy.dusk - 1, save.economy.dusk)] == [False, True]


def test_the_compile_names_a_job_or_a_word_that_a_flag_waits_on_and_nobody_has(made: Catalogue) -> None:
    wrong = replace(made.states[SHUT_IN], waits=(CardId("no_such_card"),), waits_word="no_such_word")

    got = tuple(holding_back(replace(made, states={**made.states, SHUT_IN: wrong})))

    assert tuple(holding_back(made)) == () and [("no_such_card" in line, "no words" in line) for line in got] == [(True, False), (False, True)]


@pytest.fixture(scope="module")
def nights(made: Catalogue) -> dict[str, Save]:
    """At dusk, with a mix of two jobs, one of them held, and with the other alone."""
    sheets = holding(made, CUT)
    mixes = {"both": {"cut_wood": 5000, "dig_roots": 5000}, "all": {"dig_roots": 10_000}}
    return {name: night(with_mix(pinned(sheets), name, **shares), sheets) for name, shares in mixes.items()}


def test_the_share_of_a_held_line_goes_to_the_rest_of_the_mix(made: Catalogue, nights: dict[str, Save]) -> None:
    sheets = holding(made, CUT)
    gained = dict[str, tuple[int, int]]()
    for name, dark in nights.items():
        later = on(dark, sheets, dark.economy.time + SPAN)
        gained[name] = got(later, "roots") - got(dark, "roots"), got(later, "damp_wood") - got(dark, "damp_wood")

    assert gained["both"][0] == pytest.approx(gained["all"][0], rel=0.01) and gained["both"][0] > 0 >= gained["both"][1]


def test_the_tile_the_mixs_row_and_the_row_in_next_say_the_flags_word(made: Catalogue) -> None:
    save = with_mix(pinned(made), "wood", cut_wood=10_000)
    save = done(night(save, made), made, SetQueue((QueuedRun(ROOTS),)))

    view = shown(save, made, Seam())

    tile = next(c for c in view.cards if c.card == CUT).lacks
    row = view.queue.rows[0].held
    mix = dict(view.days[0].line_waits)[CUT]
    assert [r and r.line for r in (tile, row, mix)] == [WORD] * 3 and view.words[WORD]


@pytest.fixture(scope="module")
def dark(made: Catalogue) -> Save:
    return night(pinned(made), made)


SHORT = OnStore(StoreId("damp_wood"), False, AmountMark(units(900)), AmountMark(units(900)))


@pytest.mark.parametrize("action", [SetQueue((QueuedRun(CUT),)), SetRules(PLAYER, (TapRule(SHORT, CUT),))], ids=["next", "rule"])
def test_next_and_a_rule_pass_a_held_line_over_until_the_flag_stops(made: Catalogue, dark: Save, action: Action) -> None:
    asked = done(dark, made, action)

    assert hands_on(on(asked, made, asked.economy.time + HOUR), made) != CUT
    assert hands_on(on(asked, made, dark.calendar.first_dawn + 1), made) == CUT


def test_whoever_is_on_it_finishes_the_round_and_starts_no_other(made: Catalogue) -> None:
    save = pinned(made)
    save = done(on(save, made, save.economy.dusk - 2), made, SetQueue((QueuedRun(CUT),)))
    save = on(save, made, save.economy.dusk - 1)
    assert tapped(save) == CUT

    after = on(save, made, save.economy.dusk + 1)
    later = on(after, made, after.economy.time + 6 * HOUR)

    assert tapped(after) == CUT and later.economy.orders.queue == () and tapped(later) is None


def test_a_held_build_starts_no_stage_until_the_flag_stops(made: Catalogue) -> None:
    sheets = holding(made, BUILD)
    save = pinned(sheets)
    wood = {StoreId("dry_wood"): Segment(save.economy.time, units(72), 0)}   # for the night's fires and the build: nothing dries unasked
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, **wood}))
    dark = done(night(save, sheets), sheets, SetQueue((QueuedTap(BUILD),)))

    waiting = on(dark, sheets, dark.economy.time + HOUR)
    morning = on(waiting, sheets, dark.calendar.first_dawn + 1)

    assert tapped(waiting) is None and BUILD not in waiting.economy.cards and tapped(morning) == BUILD
    card = next(c for c in shown(waiting, sheets, Seam()).cards if c.card == BUILD)
    assert card.lacks is not None and card.lacks.line == WORD


def test_a_tap_on_a_waiting_card_is_refused_with_the_flags_word(made: Catalogue) -> None:
    sheets = holding(made, BUILD)

    got = do(night(pinned(sheets), sheets), sheets, Send(BUILD, ()), Seam())

    assert isinstance(got, Refusal) and got.line == WORD


def town_at(save: Save) -> tuple[object, ...]:
    e = save.economy
    return e.time, {s: amount_in(e, s) for s in e.stores}, e.cards, e.days, e.orders


@pytest.fixture(scope="module")
def through(made: Catalogue) -> tuple[Save, Save, Save]:
    """A mix, a rule and an entry in Next: the first afternoon, the middle of the night after it, and the end of the day after that."""
    short = OnStore(StoreId("roots"), False, AmountMark(units(20)), AmountMark(units(30)))
    save = with_mix(pinned(made), "both", cut_wood=5000, dig_roots=5000)
    save = done(save, made, SetRules(PLAYER, (TapRule(short, ROOTS),)))
    save = done(save, made, SetQueue((QueuedRun(CUT),)))
    end = save.calendar.first_dawn + SPAN
    middle = on(save, made, end // 2)
    return save, middle, on(middle, made, end)


@pytest.mark.parametrize("half", [0, 1])
def test_one_absence_over_a_dusk_and_a_dawn_and_thirty_short_ones_give_the_same_town(made: Catalogue, through: tuple[Save, Save, Save], half: int) -> None:
    """In two halves, each begun with what the one before left: the dusk is in one of them and the dawn in the other."""
    short, once = through[half], through[half + 1]
    whole, end = once.economy.time - short.economy.time, once.economy.time
    for n in range(14, -1, -1):
        short = on(short, made, end - whole * n // 15)
    assert town_at(short) == town_at(once)
    night = [holds(at, made, "night_now") for at in (through[half], once)]
    assert night[0] != night[1], "a half that has no dusk and no dawn in it shows nothing"
