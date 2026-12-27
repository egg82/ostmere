"""A lens that cracked, or lenses brought in, are a walk to the far pair once the road's oil is answered (EN87): the pair is out
until it is walked."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.effects import Measured
from ashfall_app.design.ids import EffectId
from ashfall_app.design.records import Slot
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.economy.settling.counts import count_of
from ashfall_app.economy.state import Claim, Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.economy.stores import amount_in
from ashfall_app.story.lines import versions
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.nights.lamps.test_far_pair import ROAD
from tests.economy.small import Played, went
from tests.economy.towns import facts_of, holding, past

MEND = EffectId("v-1/r_dark_mend")
HOUR = 3_600
FOLK: Mapping[Name, Value] = {**ROAD, (Fact.OPENED, "i-3"): True, (Fact.OPENED, "i-6"): True,
                              (Fact.STATE, "anne_is"): "town", (Fact.STATE, "john_is"): "town"}
"""With two setters in town."""
ANSWERED: Mapping[Name, Value] = {**FOLK, (Fact.OPENED, "v-1"): True, (Fact.STATE, "road_oil"): "spirit"}
DARK: Mapping[Name, Value] = {**ANSWERED, (Fact.STATE, "road_oil"): "dark"}


def saved(nights: int, cracked: int, lenses: int = 5) -> Economy:
    """A town as the dark nights left it."""
    economy = past(holding(lamp_nights=200, lens=lenses, food=900), "iv-5/r_oil_start")
    return replace(economy, tallies={"dark_nights": nights, **{f"cracked:{n}": 1 for n in range(1, cracked + 1)}})


def in_town(made: Catalogue, economy: Economy, facts: Mapping[Name, Value] = ANSWERED) -> Played:
    return went(Played(economy, made, facts), 0)


def on(loop: Played, hours: int, step: int, folk: Mapping[Name, Value]) -> Played:
    """So many hours on, a step at a time, through every dawn."""
    made = loop.plan.catalogue
    end = loop.economy.time + hours * HOUR
    while loop.economy.time < end:
        to_dawn = loop.economy.dusk + NIGHTFALL - loop.economy.time
        loop = went(loop, Fraction(min(step * HOUR, to_dawn, end - loop.economy.time), HOUR))
        if loop.economy.time == loop.economy.dusk + NIGHTFALL:
            loop = Played(dawn(loop.economy, made, facts_of(made, folk), frozenset(), 1).economy, made, folk)
    return loop


def owed(loop: Played) -> list[Claim]:
    loop.now()
    return [claim for claim in loop.economy.claims if claim.source == MEND and claim.done_at is None]


def lamps(loop: Played) -> int:
    return count_of(Measured("game:road_lamps"), loop.economy, loop.now().town.facts, ())


def lenses(loop: Played) -> int:
    return amount_in(loop.economy, StoreId("lens")) // QUANTITY_SCALE


def read(loop: Played) -> tuple[object, object]:
    facts = loop.now().town.facts
    return facts.value((Fact.STATE, "lens_cracked")), facts.value((Fact.STATE, "lens_in"))


def walked_out(loop: Played, hours: int = 96, step: int = 24, facts: Mapping[Name, Value] = ANSWERED) -> Played:
    return on(loop, hours, step, facts)


@pytest.mark.parametrize("nights", [1, 3])
@pytest.mark.parametrize("cracked", [0, 1, 2])
def test_each_cracked_lens_owes_hours_and_a_lens(made: Catalogue, nights: int, cracked: int) -> None:
    indoors = nights == 3
    loop = in_town(made, saved(nights, cracked))
    assert read(loop) == (cracked, indoors)
    if not (cracked or indoors):
        assert not owed(loop) and lamps(loop) == 6
        return
    assert [c.whole for c in owed(loop)] == [12 * HOUR * max(1, cracked)] and lamps(loop) == 4
    loop = walked_out(loop)
    assert not owed(loop) and read(loop) == (0, False) and lenses(loop) == 5 - cracked and lamps(loop) == 6


def test_with_no_lens_in_the_store_nobody_sets_out(made: Catalogue) -> None:
    loop = walked_out(in_town(made, saved(3, 2, lenses=1)))
    assert [c.work.start_value for c in owed(loop)] == [0] and read(loop) == (2, True) and lenses(loop) == 1
    more = replace(loop.economy, stores={**loop.economy.stores, StoreId("lens"): holding(loop.economy.time, lens=2).stores[StoreId("lens")]})
    loop = walked_out(in_town(made, more))
    assert not owed(loop) and lenses(loop) == 0


def test_a_lens_that_goes_while_they_walk_leaves_no_debt_in_the_store(made: Catalogue) -> None:
    loop = walked_out(in_town(made, saved(3, 1, lenses=1)), 5, 1)
    assert [c.work.start_value > 0 for c in owed(loop)] == [True]
    stores = {name: kept for name, kept in loop.economy.stores.items() if name != StoreId("lens")}
    loop = walked_out(in_town(made, replace(loop.economy, stores=stores)))
    assert lenses(loop) == 0


def test_nothing_is_walked_while_the_oil_is_unanswered(made: Catalogue) -> None:
    loop = in_town(made, saved(3, 1), DARK)
    assert not owed(loop) and read(loop) == (1, True) and lamps(loop) == 4


def test_an_old_save_in_the_dark_counts_its_nights_with_oil_in_store(made: Catalogue) -> None:
    loop = in_town(made, saved(0, 0), DARK)
    loop = walked_out(loop, 144, facts=DARK)
    assert read(loop)[1] is True and loop.economy.tallies["dark_nights"] == 3


def test_one_long_step_over_the_walk_equals_many_short_ones(made: Catalogue) -> None:
    start = in_town(made, saved(3, 2)).economy
    long, short = walked_out(in_town(made, start), 72, 72), walked_out(in_town(made, start), 72, 1)
    assert long.economy == short.economy and not owed(long)


@pytest.mark.parametrize("seen", [{"anne_is": "town"}, {"anne_is": "away"}])
@pytest.mark.parametrize(("nights", "cracked"), [(1, 1), (1, 2), (3, 0), (3, 1), (3, 2)])
@pytest.mark.parametrize("answer", ["spirit", "hand"])
def test_no_answer_promises_light_tonight_while_the_walk_is_owed(made: Catalogue, answer: str, nights: int, cracked: int,
                                                                 seen: Mapping[str, str]) -> None:
    facts = {**ANSWERED, (Fact.STATE, "road_oil"): answer, **{(Fact.STATE, name): value for name, value in seen.items()}}
    loop = in_town(made, saved(nights, cracked), facts)
    assert owed(loop)
    [line] = versions(made, f"o_road_oil>{answer}", loop.now().town.facts)
    assert line.id.startswith(f"road_oil_to_{answer}.1.v") and "tonight" not in line.text


@pytest.mark.parametrize(("cracked", "said"), [(1, "v1.chatter.8899.v2"), (2, "v1.chatter.8899.v3")])
def test_the_talk_says_how_many_cracked(made: Catalogue, cracked: int, said: str) -> None:
    facts = {**ANSWERED, (Fact.STATE, "player_is"): "town", (Fact.STATE, "season"): "clear", (Fact.STATE, "anne_is"): "town"}
    town = in_town(made, saved(1, cracked), facts).now().town
    [line] = versions(made, Slot.CHATTER, town.facts, lambda line: line.id.startswith("v1.chatter.8899"))
    assert line.id == said
