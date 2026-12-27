"""A rate that asks hand-hours for each stage of a card (ii-2's track, on ii-4's roof), on the real sheets."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.hands.line_runs import by_sheet
from ashfall_app.economy.owners import check
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.units import RATE_SCALE
from tests.economy.small import begun, went
from tests.economy.towns import facts_of, holding

ROOF, TRACK = CardId("post_roof"), EffectId("ii-2/r_site_elk_track")


def test_every_rate_of_the_real_sheets_is_done_or_owed(made: Catalogue) -> None:
    check(made)


@pytest.mark.parametrize(("site", "hours"), [("elk", 48), ("road", 24), ("patch", 24)])
def test_each_part_of_the_roof_asks_the_track_s_hours_more_only_where_the_elk_went(made: Catalogue, site: str, hours: int) -> None:
    facts = facts_of(made, {(Fact.OPENED, "ii-2"): True, (Fact.STATE, "site"): site})
    assert made.cards[ROOF].work(facts.holds) == hours


@pytest.mark.parametrize(("site", "hours"), [("elk", 48), ("road", 24)])
def test_the_bar_that_a_tap_would_begin_has_the_stage_s_hours(made: Catalogue, site: str, hours: int) -> None:
    facts = facts_of(made, {(Fact.OPENED, "ii-2"): True, (Fact.STATE, "site"): site})
    assert by_sheet(made.cards[ROOF], facts) == hours * 3600 * RATE_SCALE


@pytest.mark.parametrize(("site", "hours"), [("elk", 48), ("road", 24)])
def test_the_hours_that_are_said_are_the_hours_that_are_worked(made: Catalogue, site: str, hours: int) -> None:
    """One pair of hands: a part is up after that many hours and not before, four times over."""
    card = replace(made.cards[ROOF], when=ALWAYS)
    only = replace(made, cards={ROOF: card}, effects={TRACK: made.effects[TRACK]}, questions={})
    town = send(holding(long_poles=8, cord=12), ROOF, ())
    loop = begun(town, only, {(Fact.OPENED, "ii-2"): True, (Fact.STATE, "site"): site}, hands={"post_roof": 1})
    for stage in range(4):
        went(loop, hours * (stage + 1) - 1 - Fraction(loop.economy.time, 3600))
        assert state_of(loop.economy, ROOF).stage == stage
        went(loop, 1)
        assert state_of(loop.economy, ROOF).stage == stage + 1
