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
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import Played, went
from tests.economy.towns import holding

SITES = {"road": "post_road", "elk": "post_elk", "patch": "post_patch"}
KEPT = tuple(EffectId(f"ii-2/r_haul_{site}") for site in SITES)


def hauling(made: Catalogue, site: str, walkers: int, rates: tuple[str, ...] = (), **stock: int) -> Played:
    """The site's card, with so many of its own sent on it, and two walks beside it."""
    card = made.cards[CardId(SITES[site])]
    assert isinstance(card.doer, ByParty)
    people = card.doer.come[1:1 + walkers]
    cards = {CardId(c): made.cards[CardId(c)] for c in (card.id, "walk_1", "walk_4")}
    states = {name: s for name, s in made.states.items() if name.endswith("_hauls") or name == "post_up"}
    only = replace(made, cards={k: replace(v, when=ALWAYS, needs={}, outcomes=()) for k, v in cards.items()},
                   effects={EffectId(r): made.effects[EffectId(r)] for r in rates},
                   people={p: (Case(ALWAYS, True),) for p in made.people}, questions={}, states=states)
    facts = {(Fact.OPENED, s): True for s in ("one", "ii-1", "ii-2")}
    facts |= {(Fact.STATE, "site"): site, (Fact.STATE, "player_is"): "town", (Fact.STAGE, "cook_pot"): 1}
    facts |= {(Fact.STATE, f"{p}_is"): "town" for p in people}
    return Played(send(holding(stones=100, stakes=100, meals=900, **stock), card.id, people), only, facts)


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
