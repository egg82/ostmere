"""The haul to the site (ii-2), on the real sheets: who it keeps off the walks, and for how long."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.effects import CardTarget
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.cardlife.parties import Why, party_now
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.owners import owing
from ashfall_app.economy.stores import mouths
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import Played, there, went
from tests.economy.towns import holding

SITES = {"road": "post_road", "elk": "post_elk", "patch": "post_patch"}
KEPT = tuple(EffectId(f"ii-2/r_haul_{site}") for site in SITES)


def hauling(made: Catalogue, site: str, walkers: int, rates: tuple[str, ...] = (),
            beside: tuple[str, ...] = ("walk_1", "walk_4"), **stock: int) -> Played:
    """The site's card, with so many of its own sent on it, and the cards beside it. With nobody to send there is no card."""
    card = made.cards[CardId(SITES[site])]
    assert isinstance(card.doer, ByParty)
    people = card.doer.come[1:1 + walkers]
    cards = {CardId(c): made.cards[CardId(c)] for c in ((card.id, *beside) if walkers else ())}
    states = {name: s for name, s in made.states.items() if name.endswith("_hauls") or name == "post_up"}
    only = replace(made, cards={k: replace(v, when=ALWAYS, needs={}, outcomes=()) for k, v in cards.items()},
                   effects={EffectId(r): made.effects[EffectId(r)] for r in rates},
                   people={p: (Case(ALWAYS, True),) for p in made.people}, questions={}, states=states)
    facts = {(Fact.OPENED, s): True for s in ("one", "ii-1", "ii-2")}
    facts |= {(Fact.STATE, "site"): site, (Fact.STATE, "player_is"): "town", (Fact.STAGE, "cook_pot"): 1}
    facts |= {(Fact.STATE, f"{p}_is"): "town" for p in people}
    town = holding(stones=100, stakes=100, meals=900, **stock)
    return Played(send(town, card.id, people) if walkers else town, only, facts)


def busy(loop: Played, walk: str) -> set[str]:
    town = loop.now().town
    return {str(c.person) for c in party_now(town, town.plan.catalogue.cards[CardId(walk)]).cant if c.why is Why.BUSY}


@pytest.mark.parametrize(("site", "walkers", "hours"), [("road", 3, 72), ("elk", 3, 48), ("patch", 2, 120)])
def test_whoever_is_sent_is_off_every_walk_until_the_last_load_is_in(made: Catalogue, site: str, walkers: int, hours: int) -> None:
    """What `r_haul_*` say: the card keeps them, whether or not the walk's own list leaves a hauler out."""
    loop = hauling(made, site, walkers)
    went(loop, hours - 1)
    trip = state_of(loop.economy, CardId(SITES[site])).trip
    assert trip and len(trip.people) == walkers
    assert busy(loop, "walk_1") == busy(loop, "walk_4") == set(trip.people)
    went(loop, 2)
    assert not busy(loop, "walk_1") and state_of(loop.economy, CardId(SITES[site])).trip is None


def test_the_three_holds_are_not_owed_since_the_party_does_them(made: Catalogue) -> None:
    for name in KEPT:
        rate = made.effects[name]
        assert CardTarget(CardId("walk_1")) in rate.reaches
    without = replace(made, effects={k: v for k, v in made.effects.items() if k not in KEPT})
    assert owing(without) == owing(made)


@pytest.mark.parametrize("walkers", [2, 3])
def test_each_hauler_eats_six_strips_a_day_out_of_the_stores_and_nothing_from_the_pot(made: Catalogue, walkers: int) -> None:
    loop = hauling(made, "road", walkers, ("ii-2/r_haul_eats",), (), smoked_strips=200)
    at_home = hauling(made, "road", 0, ("ii-2/r_haul_eats",), (), smoked_strips=200)
    went(loop, 24)
    went(at_home, 24)
    assert there(loop.economy, "smoked_strips") == 200 - 6 * walkers and there(at_home.economy, "smoked_strips") == 200
    assert there(loop.economy, "meals") - there(at_home.economy, "meals") == 6 * walkers
    went(loop, 72)
    assert there(loop.economy, "smoked_strips") == 200 - 18 * walkers and mouths(loop.now().town) == mouths(at_home.now().town)


def test_with_no_strips_the_haulers_still_eat_from_the_pot(made: Catalogue) -> None:
    loop, at_home = (hauling(made, "road", walkers, ("ii-2/r_haul_eats",), ()) for walkers in (3, 0))
    went(loop, 24)
    went(at_home, 24)
    assert there(loop.economy, "meals") == there(at_home.economy, "meals") < 900


def test_haulers_whose_strips_run_out_are_back_at_the_pot_from_then(made: Catalogue) -> None:
    loop = hauling(made, "road", 3, ("ii-2/r_haul_eats",), (), smoked_strips=9)
    at_home = hauling(made, "road", 0, ("ii-2/r_haul_eats",), ())
    went(loop, 24)
    went(at_home, 24)
    assert there(loop.economy, "smoked_strips") == 0 and there(loop.economy, "meals") - there(at_home.economy, "meals") == 9
