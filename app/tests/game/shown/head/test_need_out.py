"""What cures a need that a burning store fills, and the line that says the store is out."""
from dataclasses import replace
from fractions import Fraction
from math import ceil

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.design.opening.needs import Need, NeedFill, NeedTold, Tone
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.economy.state import NeedIs, QueuedTap, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Send, SetRules
from ashfall_app.game.api import Done, act, advance, view
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from tests.economy.small import HOUR, rate
from tests.game.opening.cut_in.test_cut_in import FIRST, HUNGRY, SECOND, at_work, made as jobs_book
from tests.game.opening.drawn.test_still_drawn import put_so
from tests.game.opening.rules.test_rule_on_need import CHOP, DOZE, begun, made as ruled_book
from tests.game.opening.test_handover import before, made
from tests.story import small

WALL = CardId("wall")
LAY = CardId("lay_to_dry")
OUT = "the fire's out: it takes {} dry wood to light"


@pytest.fixture(scope="module")
def sheets() -> Catalogue:
    return made()


def town(sheets: Catalogue, **stores: int) -> Save:
    """The end of the opening with the fire's lighter done, the wood's first scene seen and the stores as given."""
    save = put_so(before("base"), "t_first_wood", stages={"strike_fire": 1})
    at = save.economy.time
    had = {**save.economy.stores, **{StoreId(s): Segment(at, n * QUANTITY_SCALE, 0, None) for s, n in stores.items()}}
    return advance(replace(save, economy=replace(save.economy, stores=had)), sheets, at + 1).save


@pytest.fixture(scope="module")
def out(sheets: Catalogue) -> Save:
    """The fire out and damp wood lying."""
    return town(sheets, dry_wood=0, warmth=0, damp_wood=18)


@pytest.fixture(scope="module")
def bare(sheets: Catalogue) -> Save:
    """The fire out and no wood to lay."""
    return town(sheets, dry_wood=0, warmth=0, damp_wood=0)


@pytest.fixture(scope="module")
def burning(sheets: Catalogue) -> Save:
    return town(sheets, dry_wood=12, warmth=0, damp_wood=18)


@pytest.fixture
def lying(request: pytest.FixtureRequest) -> Save:
    """One of the towns above by name, got before the test is timed."""
    return request.getfixturevalue(request.param)


def cold(seen: View) -> tuple[CardId, ...]:
    return next(n.cards for n in seen.rule_needs if n.state == "cold")


def takes(save: Save) -> int:
    """How much dry wood the fire waits for."""
    amount, = {p.resume_at for p in save.economy.pauses if p.store == "dry_wood"}
    return ceil(Fraction(amount, QUANTITY_SCALE))


def lines(seen: View) -> dict[str, tuple[str, str | None] | None]:
    """Each chip's line under its cost."""
    return {f.state: f.need_out and (f.need_out.text, f.need_out.leads and f.need_out.leads.id) for f in seen.felt}


@pytest.mark.parametrize("lying", ["out", "bare"], ids=["damp wood lies", "none to lay"], indirect=True)
def test_cold_is_met_by_the_job_that_gives_what_the_fire_burns_whether_it_can_run_or_not(sheets: Catalogue, lying: Save) -> None:
    assert cold(view(lying, sheets)) == (LAY,)


def test_while_the_fire_is_out_the_need_has_a_line_that_leads_to_it(sheets: Catalogue, out: Save) -> None:
    assert takes(out) > 1 and lines(view(out, sheets)) == {"cold": (OUT.format(takes(out)), LAY), "hungry": None, "tired": None}


@pytest.mark.parametrize("short", [1, 0])
def test_the_line_stands_until_there_is_what_it_says_the_fire_takes(sheets: Catalogue, out: Save, short: int) -> None:
    at, needs = out.economy.time, takes(out)
    had = {**out.economy.stores, StoreId("dry_wood"): Segment(at, (needs - short) * QUANTITY_SCALE, 0, None)}
    got = lines(view(advance(replace(out, economy=replace(out.economy, stores=had)), sheets, at + 1).save, sheets))["cold"]
    assert (got and got[0]) == (OUT.format(needs) if short else None)


def test_while_the_fire_burns_there_is_no_line(sheets: Catalogue, burning: Save) -> None:
    assert lines(view(burning, sheets)) ["cold"] is None


def test_a_rule_on_cold_runs_it(sheets: Catalogue, out: Save) -> None:
    at = out.economy.time
    got = act(out, sheets, at, SetRules(PLAYER, (TapRule(NeedIs(StateId("cold")), LAY),)), out.actions)
    assert isinstance(got, Done), got
    after = advance(got.save, sheets, at + 60).save
    assert after.economy.cards[LAY].stage == 1 and [f.state for f in view(after, sheets).felt] == ["hungry"]


@pytest.mark.parametrize("chilly", [True, False], ids=["while it is cold", "warm"])
def test_a_tap_of_a_job_that_gives_what_burns_takes_the_hands_from_one_that_cures_nothing(chilly: bool) -> None:
    book = jobs_book()
    burn = rate("burns", On.NEED, "dry_wood", 1)
    state = replace(HUNGRY, id=StateId("chilly"), level=Level(Measures.NEED, "warmth", True, Fraction(3), Fraction(6)))
    need = Need(StoreId("warmth"), NeedFill(burn.id, None, Fraction(1)), None, NeedTold(state.id, ALWAYS, Tone.COLD, Fraction(1)))
    second = replace(book.cards[SECOND], brings={StoreId("dry_wood"): Fraction(5)})
    words = tuple(replace(book.screens[1], id=f"{what}:chilly") for what in ("need", "need_cost"))
    book = replace(book, cards={**book.cards, SECOND: second}, effects={**book.effects, burn.id: burn}, needs=(*book.needs, need),
                   states={**book.states, state.id: state}, stores=book.stores | {StoreId("warmth"), StoreId("dry_wood")}, screens=(*book.screens, *words))
    save = at_work(book, fullness=9)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("warmth"): Segment(HOUR, 0 if chilly else 9 * QUANTITY_SCALE, 0, None)}))
    save = advance(save, book, HOUR + 1).save
    got = act(save, book, HOUR + 1, Send(SECOND, ()), save.actions)
    assert isinstance(got, Done), got
    cut, waits = (QueuedTap(SECOND, began=0, taps=1), QueuedTap(FIRST, taps=1)), (QueuedTap(FIRST, began=0, taps=1), QueuedTap(SECOND, taps=1))
    assert (got.save.economy.days[PLAYER].tap, got.save.economy.orders.queue) == ((SECOND, cut) if chilly else (FIRST, waits))


@pytest.mark.parametrize(("makes", "met"), [("dry_wood", (WALL, CHOP)), ("damp_wood", (WALL,))], ids=["what burns", "a step further back"])
def test_it_is_by_what_the_filling_rate_burns_and_goes_one_step(makes: str, met: tuple[CardId, ...]) -> None:
    """A build of a later stretch that brings what burns is one of them."""
    book = ruled_book()
    standing = book.cards[CHOP].standing
    assert standing
    chop = replace(book.cards[CHOP], brings={}, standing=replace(standing, makes=((StoreId(makes), Fraction(1)),)))
    burn = rate("burns", On.NEED, "dry_wood", 1)
    need = Need(StoreId("warmth"), NeedFill(burn.id, None, Fraction(1)), None, NeedTold(StateId("chilly"), ALWAYS, Tone.COLD, Fraction(1)))
    book = replace(book, cards={**book.cards, CHOP: chop}, effects={**book.effects, burn.id: burn}, needs=(*book.needs, need),
                   states={**book.states, StateId("chilly"): small.state("chilly")}, stores=book.stores | {StoreId("warmth"), StoreId(makes)},
                   screens=(*book.screens, *(replace(book.screens[1], id=f"{what}:chilly") for what in ("need", "need_cost"))))
    got = next(n.cards for n in view(begun(book), book).rule_needs if n.state == "chilly")
    assert DOZE not in got and got == met
