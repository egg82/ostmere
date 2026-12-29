"""The haul to the site (ii-2), on the real sheets: who it keeps off the walks, and for how long."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.effects import CardTarget
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.cardlife.parties import Why, party_now
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.owners import owing
from ashfall_app.economy.stores import mouths, put
from ashfall_app.engine.core.units import units
from ashfall_app.game.known import FromEconomy
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.small import Played, there, went
from tests.economy.towns import holding

SITES = {"road": "post_road", "elk": "post_elk", "patch": "post_patch"}
KEPT = tuple(EffectId(f"ii-2/r_haul_{site}") for site in SITES)


def priced(card: Card, loads: int = 1) -> dict[str, int]:
    """What so many of the card's loads take of the stores."""
    (case,) = card.inputs
    return {str(store): int(n * loads) for store, n in case.value.items()}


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
    assert card.stages
    town = holding(**{**priced(card, card.stages), "meals": 900, **stock})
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


def waiting(made: Catalogue, rates: tuple[str, ...] = (), **stock: int) -> Played:
    """The road's first load carried, with nothing in the store for the second."""
    loop = hauling(made, "road", 3, rates, ("walk_1",), **priced(made.cards[CardId("post_road")]), **stock)
    went(loop, 13)
    return loop


def restocked(loop: Played) -> Played:
    now = loop.economy.time
    load = priced(loop.plan.catalogue.cards[CardId("post_road")])
    stores = {**loop.economy.stores, **{StoreId(store): put(units(n), now) for store, n in load.items()}}
    return went(Played(replace(loop.economy, stores=stores), loop.plan.catalogue, loop.given), 0)


def test_the_cards_whose_party_comes_home_between_loads_are_the_haulers_own(made: Catalogue) -> None:
    assert {str(c.id) for c in made.cards.values() if c.home_between} == set(SITES.values())


def test_while_a_load_waits_the_three_are_at_home_and_still_off_the_walks(made: Catalogue) -> None:
    loop = waiting(made, ("ii-2/r_haul_road",))
    state = state_of(loop.economy, CardId("post_road"))
    assert state.stage == 1 and state.trip is None and state.last_trip
    assert not busy(loop, "walk_1")
    town = loop.now().town
    walk = party_now(town, town.plan.catalogue.cards[CardId("walk_1")])
    assert set(state.last_trip.people) <= {c.person for c in walk.cant if c.why is Why.LEFT_OUT}
    kept = FromEconomy(loop.economy, loop.plan.catalogue).value((Fact.SENT, "post_road"))
    assert kept == set(state.last_trip.people)


def test_at_home_they_eat_from_the_pot_and_take_no_strips(made: Catalogue) -> None:
    loop = waiting(made, ("ii-2/r_haul_eats",), smoked_strips=200)
    strips, meals = there(loop.economy, "smoked_strips"), there(loop.economy, "meals")
    at_home = hauling(made, "road", 0, ("ii-2/r_haul_eats",), (), smoked_strips=200)
    went(loop, 24)
    went(at_home, 37)
    assert there(loop.economy, "smoked_strips") == strips and meals - there(loop.economy, "meals") > 0
    assert mouths(loop.now().town) == mouths(at_home.now().town)


def test_the_same_three_go_again_the_moment_the_load_can_be_paid_for(made: Catalogue) -> None:
    loop = waiting(made)
    before = state_of(loop.economy, CardId("post_road")).last_trip
    assert before
    again = restocked(loop)
    trip = state_of(again.economy, CardId("post_road")).trip
    assert trip and trip.people == before.people and trip.left_at == again.economy.time
    went(again, 12)
    assert state_of(again.economy, CardId("post_road")).stage == 2


def test_somebody_hurt_keeps_the_next_load_waiting_and_the_card_says_who(made: Catalogue) -> None:
    loop = waiting(made)
    who = state_of(loop.economy, CardId("post_road")).next_party
    assert who
    hurt = Played(loop.economy, loop.plan.catalogue, {**loop.given, (Fact.STATE, f"{who[0]}_is"): "away"})
    again = restocked(hurt)
    town = again.now().town
    party = party_now(town, town.plan.catalogue.cards[CardId("post_road")])
    assert state_of(again.economy, CardId("post_road")).trip is None and who[0] in {c.person for c in party.missing}


def test_the_haulers_are_known_by_their_cards_and_by_nothing_else(made: Catalogue) -> None:
    loop = hauling(made, "road", 3, ("ii-2/r_haul_eats",), (), smoked_strips=200)
    road = CardId("post_road")
    unmarked = replace(loop.plan.catalogue, cards={road: replace(loop.plan.catalogue.cards[road], home_between=False)})
    out = went(Played(loop.economy, unmarked, loop.given), 24)
    assert there(out.economy, "smoked_strips") == 200


def test_at_stewpot_the_haulers_eat_from_the_pot_as_at_home(made: Catalogue) -> None:
    loops = [hauling(made, "road", walkers, ("ii-2/r_haul_eats",), (), smoked_strips=200) for walkers in (3, 0)]
    for loop in loops:
        loop.given = {**loop.given, (Fact.STATE, "o_kitchen"): "stewpot"}
    out, at_home = (went(Played(loop.economy, loop.plan.catalogue, loop.given), 24) for loop in loops)
    assert there(out.economy, "smoked_strips") == 200 and there(out.economy, "meals") == there(at_home.economy, "meals")
