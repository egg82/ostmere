"""The shares of the player's day that the road takes: each rate so many hours for each thing it counts, as its sheet has it."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.claims import parts_of
from ashfall_app.economy.loop import Loop
from tests.economy.small import none_left
from tests.economy.towns import facts_of, holding

ROAD: dict[Name, Value] = {(Fact.OPENED, "iv-7"): True, (Fact.DONE, "first_pour"): True, (Fact.SEEN, "north_gate"): True}
BEACON = ROAD | {(Fact.STATE, "o_cold"): "beacon"}
STONES: dict[Name, Value] = {(Fact.OPENED, "v-1"): True, (Fact.STAGE, "push_2"): 1}


def lamps(n: int) -> dict[Name, Value]:
    """Lit from the gate outward, four to a stretch."""
    return {(Fact.STATE, f"lamps_{at}"): max(0, min(4, n - 4 * (at - 1))) for at in (1, 2, 3)}


def taken(made: Catalogue, rate: str, facts: dict[Name, Value], dark: bool = False, days: int = 0) -> tuple[float, float]:
    """The hours of the player's day that the rate has, and what it is short of, once the town has gone on `days`."""
    economy = holding()
    if dark:   # The far pair go out on `oil_low`, which the town reads from the last dusk.
        economy = replace(economy, tallies={"unlit:oil_low": economy.dusk})
    loop = Loop(economy, made, facts_of(made, facts))
    if days:
        loop.run(days * 86_400)
    parts = [p for p in parts_of(loop.now().town, (PLAYER,), {}, set(), none_left, {}, ()).get(PLAYER, ()) if p.source == rate]
    return float(sum(p.of_day for p in parts) * 24), float(sum(p.short for p in parts) * 24)


@pytest.mark.parametrize(("rate", "facts", "lit", "dark"), [
    ("iv-7/r_beacon_share", BEACON, (4, 6, 12), (2, 4, 10)),
    ("iv-7/r_road_plain_share", ROAD, (2, 3, 6), (1, 2, 5))])
def test_each_lamp_on_the_road_takes_its_hours_and_a_dark_one_none(made: Catalogue, rate: str, facts: dict[Name, Value],
                                                                     lit: tuple[int, ...], dark: tuple[int, ...]) -> None:
    for n, whole, less in zip((4, 6, 12), lit, dark, strict=True):
        assert taken(made, rate, facts | lamps(n)) == (whole, 0), n
        assert taken(made, rate, facts | lamps(n), dark=True) == (less, 0), n
    assert taken(made, rate, facts | lamps(0)) == (0, 0)


def test_the_plain_lamps_standing_in_take_nothing_of_the_player(made: Catalogue) -> None:
    standing_in = BEACON | lamps(12) | {(Fact.STATE, "lamps_gone"): 1, (Fact.STATE, "o_press_on"): "back"}
    assert taken(made, "iv-7/r_beacon_share", standing_in) == (11, 0)


@pytest.mark.parametrize(("walkers", "had", "short"), [(0, 0, 0), (1, 2, 0), (4, 8, 0), (6, 12, 0), (12, 24, 0), (13, 24, 2)])
def test_each_walker_with_warm_stones_takes_two_hours_and_no_more_than_the_day(made: Catalogue, walkers: int, had: int, short: int) -> None:
    facts = STONES | {(Fact.STATE, "coats_stones"): walkers}
    assert taken(made, "v-1/r_stones_share", facts) == (had, short)
    assert taken(made, "v-1/r_stones_share", facts, dark=True) == (had, short), "the lamps are nothing to it"
    assert taken(made, "v-1/r_stones_share", facts | {(Fact.SEEN, "B46"): True}) == (0, 0)


def test_the_twelve_lamps_and_their_second_working_are_what_the_card_says(made: Catalogue) -> None:
    """12 hours and 4, as card_fill_in.3.beacon adds them."""
    assert [taken(made, rate, BEACON | lamps(12))[0] for rate in ("iv-7/r_beacon_share", "iv-7/r_beacon_second")] == [12, 4]


def test_a_town_already_on_the_road_plays_on_with_the_share_held(made: Catalogue) -> None:
    """With no oil in store the far pair go dark at the first dusk, so four of its six are left."""
    assert taken(made, "iv-7/r_beacon_share", BEACON | lamps(6), days=2) == (4, 0)


@pytest.mark.parametrize("road_oil", ["spirit", "hand", "dark"])
def test_once_the_roads_oil_is_set_the_far_pair_is_not_warmed_by_hand_and_comes_off_once(made: Catalogue, road_oil: str) -> None:
    facts = ROAD | lamps(12) | {(Fact.STATE, "road_oil"): road_oil}
    assert taken(made, "iv-7/r_road_plain_share", facts) == (5, 0)
    assert taken(made, "iv-7/r_road_plain_share", facts, dark=True) == (5, 0)
    lensless = facts | {(Fact.OPENED, "v-1"): True, (Fact.STATE, "lens_cracked"): 1}
    assert taken(made, "iv-7/r_road_plain_share", lensless, dark=True) == (5, 0)
