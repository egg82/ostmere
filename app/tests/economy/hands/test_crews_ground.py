"""A crew that no card names has its hours on the `works` of its row (i-5/r_field, i-5/r_road, and the road rows of i-6 and i-7)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import BeatId, CrewId, EffectId, PersonId, StateId
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.state import CardShare, CardState, Day, Economy, Mix, Segment
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.small import Played
from tests.economy.towns import holding

SINGERS = frozenset(PersonId(who) for who in ("alice", "elizabeth", "joan"))
FACTS: dict[Name, Value] = {**{(Fact.OPENED, f"i-{n}"): True for n in range(7)}, (Fact.SEEN, "hall_paced"): True,
                            (Fact.STATE, "season"): "clear", (Fact.STATE, "road_way"): "robert",
                            **{(Fact.STATE, f"{who}_is"): "town" for who in ("player", "mary", "robert", "anne", *SINGERS)}}
GROUND = {"field": ("dig_roots",), "road": ("road_start",)}
ANYWHERE = frozenset({"dig_roots", "walk_snares", "cut_wood"})
ROAD_BEGUN = replace(holding(), cards={CardId("road_start"): CardState(work=Segment(0, 0, 0))})
"""A length of the road is under way: a build has nobody's hands until one is."""
BEDS_BEGUN = replace(holding(), cards={CardId("bed_stones"): CardState(work=Segment(0, 0, 0))})
ROBERT = frozenset({PersonId("robert")})


def singers_hours(made: Catalogue, economy: Economy, facts: dict[Name, Value], whose: frozenset[PersonId] = SINGERS) -> dict[str, Fraction]:
    """The hand-hours an hour that the three, or `whose`, give each card first."""
    loop = Played(economy, made, facts, Asks(hands_now))
    out: dict[str, Fraction] = {}
    for worker in loop.now().workers:
        hands = sum((n for who, n in worker.people if who in whose), Fraction(0))
        for card, share in worker.plans[0].items():
            if hands:
                out[card] = out.get(card, Fraction(0)) + hands * share
    return out


@pytest.mark.parametrize(("choir", "rate"), [("field", "i-5/r_field"), ("road", "i-5/r_road")])
def test_all_of_the_singers_hours_are_on_the_works_of_their_row(made: Catalogue, choir: str, rate: str) -> None:
    got = singers_hours(made, ROAD_BEGUN, {**FACTS, (Fact.STATE, "choir_work"): choir})
    assert got == dict.fromkeys(GROUND[choir], made.effects[EffectId(rate)].amount)


def test_while_neither_holds_their_hours_go_about_the_town(made: Catalogue) -> None:
    assert ANYWHERE <= singers_hours(made, ROAD_BEGUN, FACTS).keys()


def test_the_scene_that_turns_the_season_ends_their_choice(made: Catalogue) -> None:
    assert made.beats[BeatId("I1")].sets[StateId("choir_work")] == SetTo(None)


def test_a_build_of_theirs_has_hands_only_while_a_stage_is_under_way(made: Catalogue) -> None:
    facts = {**FACTS, (Fact.STATE, "choir_work"): "field", (Fact.STATE, "o_mary"): True}
    assert singers_hours(made, BEDS_BEGUN, facts) == {"dig_roots": Fraction(3, 2), "bed_stones": Fraction(3, 2)}


def test_a_crew_that_holds_in_every_case_takes_its_works_too(made: Catalogue) -> None:
    assert singers_hours(made, ROAD_BEGUN, FACTS, ROBERT).keys() == {"road_start"}


def test_a_mix_that_the_player_has_set_for_the_crew_stands(made: Catalogue) -> None:
    mix = Mix(MixId("own"), "own", (CardShare(CardId("walk_snares"), 10_000),))
    economy = replace(holding(), mixes=(mix,), days={CrewId("field"): Day(mix.id)})
    assert singers_hours(made, economy, {**FACTS, (Fact.STATE, "choir_work"): "field"}) == {"walk_snares": 3}
