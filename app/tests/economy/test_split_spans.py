"""Stopping anywhere on the way gives the same economy, on the real catalogue, with somebody at work on the first cards and dawns between the days."""
import random
from collections.abc import Mapping
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, SkillId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import Played, pinned, through
from tests.economy.towns import HUNG, facts_of, holding, past

HOUR = 3600
FACTS: dict[Name, Value] = {
    (Fact.OPENED, "i-1"): True, (Fact.OPENED, "i-2"): True, (Fact.STAGE, "clay_hearth"): 1, (Fact.STAGE, "cook_pot"): 1,
    (Fact.SEEN, "SL11"): True, (Fact.STATE, "season"): "still", (Fact.STATE, "bank_way"): "hers", **HUNG}
HANDS = {"cut_wood": Fraction(1, 3), "dig_roots": Fraction(2, 7), "walk_snares": Fraction(1, 5), "cook_pot": Fraction(3, 7),
         "twist_cord": Fraction(5)}
MINE = Worker(((PLAYER, Fraction(1)),), ({CardId("cut_wood"): Fraction(5, 9)},))
"""The player's own hands, whose work raises a skill on the way."""


NIGHTS: dict[Name, Value] = {
    **FACTS, (Fact.OPENED, "i-3"): True, (Fact.STATE, "bait_now"): "out", (Fact.OPENED, "iv-5"): True, (Fact.SEEN, "WA1"): True, (Fact.SEEN, "fog_turn"): True,
    (Fact.STATE, "night_face"): "open", (Fact.OPENED, "iii-7"): True, (Fact.SEEN, "spoon_down"): True, (Fact.STATE, "mary_is"): "hurt",
    (Fact.STATE, "ladle_by"): "children", (Fact.STATE, "mary_digs"): "stone"}
"""With things that draw on the stores by night, one of them the lamps, whose oil is read at dusk, and rates on what the cards give, one of
them by night."""
DAWNS = (0, 86_400, 2 * 86_400)
"""Of a town that is at 1,234 seconds as it begins, so that the first is behind it."""


def played(made: Catalogue, stops: list[int]) -> Economy:
    """Up to each stop, and through every dawn on the way."""
    economy = past(holding(1234, dry_wood=9, damp_wood=5, roots=3, meat=1, meals=2, smoked_strips=20, lamp_nights=20), "iv-5/r_oil_start")
    given: Mapping[Name, Value] = NIGHTS
    for stop in sorted({*stops, *(d for d in DAWNS if 1234 < d <= stops[-1])}):
        loop = through(Played(economy, made, given, Asks(lambda _: (*pinned(HANDS), MINE))), stop)
        given = loop.given
        economy = dawn(loop.economy, made, facts_of(made, given), frozenset(), 1).economy if stop in DAWNS else loop.economy
    return economy


@pytest.mark.parametrize("seed", range(3))
def test_a_span_cut_anywhere_ends_the_same(made: Catalogue, seed: int) -> None:
    rng, end = random.Random(seed), 2 * 86_400 + 6 * HOUR
    whole = played(made, [end])
    assert whole.pauses and any(name.startswith("full:") for name in whole.tallies)
    assert whole.tallies["unlit:oil_out"] == 86_400 + 12 * HOUR
    assert 4 * HOUR < whole.skills[SkillId("woodcutting")].work.start_value
    assert played(made, [*sorted(rng.sample(range(1235, end), 12)), 12 * HOUR, 36 * HOUR, end]) == whole


def test_the_yields_above_hold(made: Catalogue) -> None:
    facts = facts_of(made, NIGHTS)
    assert all(facts.holds(made.effects[EffectId(name)].when) for name in ("iii-7/r_children_burnt", "i-2/r_mary_wall"))


def test_a_night_passes_on_the_way(made: Catalogue) -> None:
    """The dawns above are not empty ones."""
    assert amount_in(dawn(holding(86_400), made, facts_of(made, FACTS), frozenset(), 1).economy, StoreId("dry_wood")) == units(8)
