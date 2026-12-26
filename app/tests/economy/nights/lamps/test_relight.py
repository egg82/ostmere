"""A far pair that went dark stays dark until a setter has walked out to it (EN129): one walk for each time it goes dark, started only
while there is oil for the pair."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.economy.state import Claim, Economy
from ashfall_app.economy.steps import dawn
from tests.economy.nights.lamps.test_far_pair import ROAD, whole
from tests.economy.nights.lamps.test_lamps_after import far, stocked
from tests.economy.small import Played, went
from tests.economy.test_dusk import dark
from tests.economy.towns import facts_of, holding, past

WALK = EffectId("iv-7/r_dark_relight")
PLENTY = 200
HOUR = 3_600
FOLK: Mapping[Name, Value] = {**ROAD, (Fact.OPENED, "i-3"): True, (Fact.OPENED, "i-6"): True,
                              (Fact.STATE, "anne_is"): "town", (Fact.STATE, "john_is"): "town"}
"""With two setters in town."""


def town(made: Catalogue, economy: Economy) -> Played:
    """With the town's own people, who work off what is owed."""
    return Played(economy, made, FOLK)


def north(made: Catalogue) -> Played:
    """With no oil."""
    return town(made, past(holding(lamp_nights=0), "iv-5/r_oil_start"))


def walks(loop: Played) -> list[Claim]:
    loop.now()
    return [claim for claim in loop.economy.claims if claim.source == WALK]


def oil(loop: Played, n: int) -> Played:
    return town(loop.plan.catalogue, stocked(loop.economy, n))


def walked(loop: Played) -> int:
    return walks(loop)[0].work.start_value


def on(loop: Played, hours: int, step: int = 1, folk: Mapping[Name, Value] = FOLK) -> Played:
    """So many hours on, a step at a time, through every dawn."""
    made = loop.plan.catalogue
    end = loop.economy.time + hours * HOUR
    while loop.economy.time < end:
        to_dawn = loop.economy.dusk + NIGHTFALL - loop.economy.time
        loop = went(loop, Fraction(min(step * HOUR, to_dawn, end - loop.economy.time), HOUR))
        if loop.economy.time == loop.economy.dusk + NIGHTFALL:
            loop = Played(dawn(loop.economy, made, facts_of(made, folk), frozenset(), 1).economy, made, folk)
    return loop


def test_the_oil_gone_back_for_a_night_gone_again_and_back_for_good(made: Catalogue) -> None:
    loop = went(north(made), 13)
    assert far(loop) == "dark" and len(walks(loop)) == 1
    for n in (int(whole(made)), 0):
        loop = on(oil(loop, n), 24, 24)
        assert far(loop) == "dark" and len(walks(loop)) == 1 and walked(loop) == 0, "no oil for the pair, so nobody sets out"
    loop = oil(loop, PLENTY)
    seen = list[str]()
    for _ in range(72):
        loop = on(loop, 1)
        seen.append(str(far(loop)))
        assert len(walks(loop)) <= 1
    assert seen[-1] == "lit" and not walks(loop)
    assert seen == sorted(seen), "dark until it is lit, and lit once"


def part_walked(made: Catalogue) -> Played:
    """An hour into the walk."""
    loop = oil(went(north(made), 13), PLENTY)
    loop = on(loop, 23, 24)
    assert "oil_low" not in dark(loop)
    return on(loop, 1)


def test_what_was_walked_is_kept_when_the_oil_gives_out(made: Catalogue) -> None:
    loop = part_walked(made)
    part = walked(loop)
    assert far(loop) == "dark" and 0 < part < walks(loop)[0].whole * 1000
    out = replace(loop.economy, tallies={**loop.economy.tallies, "unlit:oil_low": loop.economy.time})
    loop = on(oil(town(made, out), 0), 48, 24)
    assert far(loop) == "dark" and len(walks(loop)) == 1 and walked(loop) == part


def test_one_long_step_over_the_walk_equals_many_short_ones(made: Catalogue) -> None:
    start = oil(went(north(made), 13), PLENTY).economy
    long, short = on(town(made, start), 72, 72), on(town(made, start), 72)
    assert long.economy == short.economy and far(long) == "lit"


def test_a_saved_town_whose_pair_is_dark_owes_one_walk(made: Catalogue) -> None:
    saved = went(north(made), 13).economy
    spent = {name: n for name, n in saved.spent.items() if name != WALK}
    unowed = went(town(made, replace(saved, spent=spent, claims=())), 0)
    assert far(unowed) == "dark" and len(walks(unowed)) == 1
    lit = {name: at for name, at in saved.tallies.items() if not name.startswith("unlit:")}
    half = went(town(made, replace(saved, spent=spent, tallies=lit)), 0)
    assert far(half) == "dark" and len(walks(half)) == 1, "lit by the old rule with the walk still to do"
    done = went(town(made, replace(saved, claims=())), 0)
    assert far(done) == "dark" and not walks(done), "walked already"
    done = on(oil(done, PLENTY), 24, 24)
    assert far(done) == "lit" and not walks(done)
