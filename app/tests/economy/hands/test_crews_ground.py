"""The singers' hours are on the ground their rate names (i-5/r_field, i-5/r_road): a crew with no card of its own takes those."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import CrewId, EffectId, PersonId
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


def singers_hours(made: Catalogue, economy: Economy, facts: dict[Name, Value]) -> dict[str, Fraction]:
    """The hand-hours an hour that the three give each card first."""
    loop = Played(economy, made, facts, Asks(hands_now))
    out: dict[str, Fraction] = {}
    for worker in loop.now().workers:
        hands = sum((n for who, n in worker.people if who in SINGERS), Fraction(0))
        for card, share in worker.plans[0].items():
            if hands:
                out[card] = out.get(card, Fraction(0)) + hands * share
    return out


@pytest.mark.parametrize(("choir", "rate"), [("field", "i-5/r_field"), ("road", "i-5/r_road")])
def test_all_of_the_singers_hours_are_on_the_ground_their_rate_names(made: Catalogue, choir: str, rate: str) -> None:
    got = singers_hours(made, ROAD_BEGUN, {**FACTS, (Fact.STATE, "choir_work"): choir})
    assert got == dict.fromkeys(GROUND[choir], made.effects[EffectId(rate)].amount)


@pytest.mark.parametrize("more", [{(Fact.STATE, "season"): "still"}, {}], ids=["in the Still", "with nothing chosen"])
def test_while_neither_holds_their_hours_go_about_the_town(made: Catalogue, more: dict[Name, Value]) -> None:
    facts = {**FACTS, **more, **({(Fact.STATE, "choir_work"): "field"} if more else {})}
    assert ANYWHERE <= singers_hours(made, ROAD_BEGUN, facts).keys()


def test_a_mix_that_the_player_has_set_for_the_crew_stands(made: Catalogue) -> None:
    mix = Mix(MixId("own"), "own", (CardShare(CardId("walk_snares"), 10_000),))
    economy = replace(holding(), mixes=(mix,), days={CrewId("field"): Day(mix.id)})
    assert singers_hours(made, economy, {**FACTS, (Fact.STATE, "choir_work"): "field"}) == {"walk_snares": 3}
