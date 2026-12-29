"""A crew's rule cuts into a running bar (SC75, ruling 546c): what its card was given and what is done of it are kept, it goes on from
there once the rule lets go, and it is paid for once."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CrewTarget, On
from ashfall_app.design.ids import PersonId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import AmountMark, CardShare, Day, Mix, MixRule, OnStore, Otherwise
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE, RATE_SCALE, units
from tests.economy.hands.test_hands import ANN, CUT, WOOD, crewed, mix, of_crew, on, town
from tests.economy.small import HOUR, Played, card, line, rate, small, there, through

BEAMS = CardId("beams")
LOW = OnStore(StoreId("wood"), False, AmountMark(units(3)), AmountMark(units(6)))
MINUTE = 60


def book(minutes: int, **price: int) -> Catalogue:
    """The town burns one wood a minute, and the crew's one pair of hands cuts four."""
    beams = replace(card("beams", price), work_hh=(Case(ALWAYS, Fraction(minutes, 60)),))
    cut = replace(line("cut", {"wood": 240}), doer=of_crew(CUT, WOOD).doer)
    return crewed(small(rate("burn", On.STORE, "wood", -60), cards=(of_crew(beams, WOOD), cut), mouths=1), (WOOD, (ANN,)))


def ruled(made: Catalogue, wood: int, stone: int = 0) -> Played:
    return town(made, mix("beams", beams=10_000), mix("cut", cut=10_000),
                days={WOOD: Day(mix("beams").id, (MixRule(LOW, mix("cut").id),))}, wood=wood, stone=stone)


def done(loop: Played) -> int:
    """Seconds of one pair of hands."""
    work = state_of(loop.economy, BEAMS).work
    assert work
    return work.start_value // RATE_SCALE


def watched(loop: Played, to: int) -> tuple[int, int | None]:
    """Second by second to `to`: how many of them the rule had, and when the card was done."""
    cut, end = 0, None
    for at in range(loop.economy.time, to):
        cut += end is None and on(loop) == {ANN: {"cut": 1}}
        through(loop, at + 1)
        end = at + 1 if end is None and state_of(loop.economy, BEAMS).stage else end
    return cut, end


def test_cut_in_half_way_it_keeps_what_it_was_given_and_what_is_done() -> None:
    """Five wood are under three just past two minutes, and back at six a minute later."""
    loop = through(ruled(book(4, stone=4), wood=5, stone=10), 2 * MINUTE)
    assert (on(loop), done(loop), there(loop.economy, "stone")) == ({ANN: {"beams": 1}}, 120, 6)
    through(loop, 2 * MINUTE + 1)
    assert on(loop) == {ANN: {"cut": 1}}
    through(loop, 3 * MINUTE)
    assert (on(loop), done(loop), there(loop.economy, "stone")) == ({ANN: {"cut": 1}}, 121, 6)
    assert state_of(loop.economy, BEAMS).paid == {"stone": units(4)}
    through(loop, 3 * MINUTE + 2)
    assert (on(loop), done(loop), there(loop.economy, "stone")) == ({ANN: {"beams": 1}}, 121, 6)
    through(loop, 5 * MINUTE)
    assert (state_of(loop.economy, BEAMS).stage, done(loop)) == (0, 239)
    through(loop, 5 * MINUTE + 1)
    assert (state_of(loop.economy, BEAMS).stage, there(loop.economy, "stone")) == (1, 6)


def test_cut_in_twice_it_is_paid_for_once_and_ends_later_by_the_time_cut_out() -> None:
    loop = ruled(book(8, stone=4), wood=5, stone=10)
    cut, end = watched(loop, 11 * MINUTE)
    assert (cut, end) == (122, 8 * MINUTE + 122) and there(loop.economy, "stone") == 6


def test_a_rule_that_its_own_price_sets_off_cuts_in_and_the_price_is_not_taken_again() -> None:
    """The card takes four of six wood, so that the rule holds from its first instant until there are six again."""
    loop = through(ruled(book(2, wood=4), wood=6), 0)
    assert (on(loop), there(loop.economy, "wood")) == ({ANN: {"cut": 1}}, 2)
    through(loop, MINUTE)
    assert (on(loop), done(loop), there(loop.economy, "wood")) == ({ANN: {"cut": 1}}, 0, 5)
    through(loop, 80)
    assert (on(loop), there(loop.economy, "wood")) == ({ANN: {"beams": 1}}, 6)
    through(loop, 110)
    assert (done(loop), there(loop.economy, "wood")) == (30, Fraction(11, 2))
    cut, end = watched(loop, 6 * MINUTE)
    assert cut == 0 and end == 80 + 2 * MINUTE


@pytest.mark.parametrize("price", ["stone", "wood"])
def test_played_back_at_once_or_watched_each_second_it_comes_to_the_same(price: str) -> None:
    whole, each = (ruled(book(8, **{price: 4}), wood=9, stone=10) for _ in range(2))
    to = 11 * MINUTE
    through(whole, to)
    cut, end = watched(each, to)
    assert cut > 0 and end == 8 * MINUTE + cut
    assert whole.now().town.economy == each.now().town.economy


def test_every_crew_job_of_the_sheets_keeps_its_bar_and_its_price(made: Catalogue) -> None:
    """Each alone, at the first hours and price that its sheet lists, with one pair of hands. A rule has them for an hour at half of its bar."""
    jobs = {c.id: (c, c.doer.crew.crew, c.work_hh[0].value) for c in made.cards.values()
            if isinstance(c.doer, ByCrew) and isinstance(c.doer.crew, CrewTarget) and not c.standing and not c.hours_out and not c.passes and c.work_hh}
    jobs = {name: job for name, job in jobs.items() if job[2]}
    assert len(jobs) > 10
    for name, (job, crew, hours) in jobs.items():
        half, price = int(hours * HOUR) // 2, dict[StoreId, Fraction](job.inputs[0].value if job.inputs else {})
        plain = replace(job, when=ALWAYS, needs={}, settings=(), outcomes=(), work_hh=(Case(ALWAYS, hours),), inputs=(Case(ALWAYS, price),))
        alone = crewed(small(cards=(plain, of_crew(CUT, crew)), mouths=1), (crew, (ANN,)))
        own, ruled = Day(MixId("job")), Day(MixId("job"), (MixRule(Otherwise(), MixId("cut")),))
        loop = town(alone, Mix(MixId("job"), "job", (CardShare(name, 10_000),)), mix("cut", cut=10_000), days={crew: own})
        loop.economy = replace(loop.economy, stores={s: put(int(n * QUANTITY_SCALE), 0) for s, n in sorted(price.items())})
        through(loop, half)
        begun = state_of(loop.economy, name)
        assert begun.work and begun.work.start_value == half * RATE_SCALE, name
        for day, to in ((ruled, half + HOUR), (own, half + HOUR + half - 1)):
            loop.economy = replace(loop.economy, days={PersonId(crew): day})
            through(loop, to)
            assert (state_of(loop.economy, name).stage, state_of(loop.economy, name).paid) == (0, begun.paid), name
        assert there(loop.economy, "wood") >= 1
        through(loop, HOUR + int(hours * HOUR))
        assert state_of(loop.economy, name).stage == 1, name
