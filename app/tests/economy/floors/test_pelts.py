"""Wolf hair after the first season (758): 4 pelts from the far packs at each season's turn, more from the walks for a
few turns, and each pelt combed into 2 wolf hair as it comes, once the player knows of hair."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import BeatId, EffectId
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import SeasonTurned, apply, dawn
from ashfall_app.economy.nights.dawns import Dawn
from tests.economy.small import DAY, HOUR, begun, there
from tests.economy.towns import facts_of, holding

COMB = "ii-5/r_hair_pelt"
FAR = "ii-5/r_far_packs"
CLEAR: dict[Name, Value] = {(Fact.OPENED, "ii-5"): True, (Fact.SEEN, "B23"): True, (Fact.SEEN, "clear_turn"): True}
"""The pack has been run through, and the season has turned to the Clear."""
KNOWN: dict[Name, Value] = {**CLEAR, (Fact.STATE, "hair_known"): True}


def only(made: Catalogue, *names: str) -> Catalogue:
    return replace(made, effects={EffectId(n): made.effects[EffectId(n)] for n in names}, cards={}, people={}, bill=())


def with_a_limit(made: Catalogue) -> Catalogue:
    """The hair as it would be if it weren't a find: the limit of any other item."""
    hair = "item:wolf_hair"
    assert any(s.id == hair and s.fields["comes_by"] == "find" for s in made.screens)
    return replace(made, screens=tuple(replace(s, fields={**s.fields, "comes_by": "scene"}) if s.id == hair else s for s in made.screens))


def turns(made: Catalogue, economy: Economy, facts: dict[Name, Value], n: int = 1, by: str | None = None) -> Economy:
    for _ in range(n):
        economy = apply(economy, made, facts_of(made, facts), (SeasonTurned(BeatId(by) if by else None),)).economy
    return economy


def swept(made: Catalogue, economy: Economy, facts: dict[Name, Value]) -> Economy:
    loop = begun(economy, made, facts)
    assert loop.run(HOUR) is None
    return loop.economy


def held(economy: Economy) -> tuple[int, int]:
    return int(there(economy, "wolf_pelts")), int(there(economy, "wolf_hair"))


def town() -> Economy:
    return holding(wolf_pelts=0, wolf_hair=0)


@pytest.mark.parametrize("n", [1, 3])
def test_the_far_packs_are_4_pelts_at_every_turn(made: Catalogue, n: int) -> None:
    one = only(made, FAR, COMB)
    assert held(turns(one, town(), CLEAR, n)) == (4 * n, 0)
    assert held(turns(one, town(), KNOWN, n)) == (0, 8 * n)


def test_after_the_ending_a_turn_on_a_dawn_brings_them_too(made: Catalogue) -> None:
    one = only(made, FAR, COMB)
    economy = swept(one, town(), KNOWN)
    loop = begun(economy, one, KNOWN)
    assert loop.run(DAY) is None
    assert held(dawn(loop.economy, one, facts_of(one, KNOWN), frozenset({Dawn.TURN}), 1).economy) == (0, 8)


def test_the_turn_that_brings_the_clear_is_the_one_that_pelts_in_pays(made: Catalogue) -> None:
    one = only(made, FAR)
    first = turns(one, town(), CLEAR, by="clear_turn")
    assert held(first) == (0, 0)
    assert held(turns(one, first, CLEAR)) == (4, 0)


@pytest.mark.parametrize(("name", "seen", "each", "times"), [
    ("ii-5/r_jump_5", "wolves_1", 2, 2), ("ii-5/r_jump_7", "count_1", 1, 3), ("ii-5/r_jump_9", "count_2", 1, 1)])
def test_the_walks_bring_more_for_so_many_turns(made: Catalogue, name: str, seen: str, each: int, times: int) -> None:
    one = only(made, name)
    facts: dict[Name, Value] = {**CLEAR, (Fact.SEEN, seen): True}
    before = swept(one, town(), facts)
    assert held(before) == (0, 0), "nothing before a turn"
    assert held(turns(one, before, facts, by="clear_turn")) == (0, 0)
    assert held(turns(one, before, facts, times)) == (each * times, 0)
    assert held(turns(one, before, facts, times + 3)) == (each * times, 0)


def test_a_save_that_was_given_the_once_rate_is_not_given_it_again(made: Catalogue) -> None:
    one = only(made, "ii-5/r_jump_9")
    old = replace(town(), spent={EffectId("ii-5/r_jump_9"): 1})
    assert held(turns(one, old, {**CLEAR, (Fact.SEEN, "count_2"): True}, 2)) == (0, 0)


@pytest.mark.parametrize(("pelts", "left", "hair"), [(0, 0, 0), (1, 0, 2), (36, 0, 72)])  # a find has no limit
def test_those_in_the_store_are_combed_once_hair_is_known(made: Catalogue, pelts: int, left: int, hair: int) -> None:
    one = only(made, COMB)
    start = holding(wolf_pelts=pelts, wolf_hair=0, pelts=3, singed_coats=2)
    unknown = swept(one, start, CLEAR)
    assert held(unknown) == (pelts, 0)
    known = swept(one, unknown, KNOWN)
    assert held(known) == (left, hair) and held(swept(one, known, KNOWN)) == (left, hair)
    assert (there(known, "pelts"), there(known, "singed_coats")) == (3, 2)


STAKES = "ii-7/r_stakes_hair"
"""The ward along the stakes, which takes 6 hair."""


def taken(made: Catalogue, one: Catalogue, economy: Economy, times: int = 1) -> Economy:
    return apply(economy, one, facts_of(one, KNOWN), (made.effects[EffectId(STAKES)],) * times).economy


@pytest.mark.parametrize(("hair", "after"), [(34, (0, 36)), (35, (1, 35)), (36, (1, 36))])
def test_a_pelt_waits_until_there_is_room_for_all_of_its_hair(made: Catalogue, hair: int, after: tuple[int, int]) -> None:
    one = only(with_a_limit(made), COMB)
    assert held(swept(one, holding(wolf_pelts=1, wolf_hair=hair), KNOWN)) == after


def test_the_next_is_combed_whenever_the_hair_goes_down_and_one_long_step_is_many(made: Catalogue) -> None:
    one = only(with_a_limit(made), COMB)
    full = swept(one, holding(wolf_pelts=8, wolf_hair=36), KNOWN)
    assert held(full) == (8, 36)
    first = taken(made, one, full)
    assert held(first) == (5, 36)
    assert held(taken(made, one, full, 2)) == held(taken(made, one, first)) == (2, 36)


@pytest.mark.parametrize(("hair", "after"), [(0, (1, 100)), (1, (1, 101)), (36, (2, 36))])
def test_a_pelt_with_more_hair_than_the_store_can_hold_is_combed_whole_while_there_is_room(
        made: Catalogue, hair: int, after: tuple[int, int]) -> None:
    one = only(with_a_limit(made), COMB)
    one = replace(one, effects={EffectId(COMB): replace(one.effects[EffectId(COMB)], amount=Fraction(100))})
    combed = swept(one, holding(wolf_pelts=2, wolf_hair=hair), KNOWN)
    assert held(combed) == after and held(swept(one, combed, KNOWN)) == after
