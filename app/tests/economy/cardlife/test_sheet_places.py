"""The sheets' rates on how many a card takes (ii-7), on the real walks, and the one that another row does already (ii-5)."""
from collections.abc import Mapping
from dataclasses import replace

from ashfall_app.design.cards import ByParty, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Value
from ashfall_app.design.ids import PLAYER, EffectId, PersonId, StateId
from ashfall_app.economy.cardlife import one_round
from ashfall_app.economy.cardlife.parties import Party, Why, party_now
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.owners import owing
from ashfall_app.engine.core.ids import CardId, OfferId, StoreId
from tests.economy.small import Played, went
from tests.economy.towns import holding, units

RATES = (EffectId("ii-7/r_way_alone"), EffectId("ii-7/r_way_party_more"))
WALKS = tuple(CardId(f"walk_{n}") for n in ("1", "4", "steam"))
JOHN, MARTIN = PersonId("john"), PersonId("martin")


def walking(made: Catalogue, way: str | None, card: str = "walk_1", named: tuple[PersonId, ...] | None = None,
            rates: tuple[EffectId, ...] = RATES, more: Mapping[Name, Value] | None = None) -> Played:
    """The walks with everybody at home, under the way the town has picked, and with `named` sent on one."""
    cards = {c: replace(made.cards[c], when=ALWAYS, needs={}, inputs=()) for c in WALKS}
    only = replace(made, cards=cards, effects={r: made.effects[r] for r in rates},
                   people={p: (Case(ALWAYS, True),) for p in made.people}, questions={})
    town = holding(meals=900)
    return Played(send(town, CardId(card), named) if named is not None else town, only, told(way) | dict(more or {}))


def told(way: str | None) -> dict[Name, Value]:
    facts: dict[Name, Value] = {(Fact.OPENED, s): True for s in ("one", "ii-1", "ii-2", "ii-7")}
    facts |= {(Fact.STATE, f"{p}_is"): "town" for p in ("player", "john", "elizabeth", "martin", "edith", "baldwin", "anne")}
    facts |= {(Fact.STAGE, "cook_pot"): 1, (Fact.STATE, "edith_at"): "walks"}
    return facts | ({(Fact.STATE, StateId("o_way")): way} if way else {})


def party(loop: Played, card: str) -> Party:
    town = loop.now().town
    return party_now(town, town.plan.catalogue.cards[CardId(card)])


def test_alone_there_is_no_place_beside_the_player_on_any_walk(made: Catalogue) -> None:
    loop = walking(made, "alone")
    one, along = party(loop, "walk_1"), party(loop, "walk_steam")
    assert (one.places, one.least) == (1, 1)
    assert {c.person for c in one.cant if c.why is Why.LEFT_OUT} == {"john", "elizabeth", "martin"}
    assert (along.places, along.along) == (0, (PLAYER,))


def test_alone_a_party_named_before_the_pick_goes_as_the_player(made: Catalogue) -> None:
    loop = walking(made, "alone", named=(PLAYER, JOHN, MARTIN))
    trip = state_of(went(loop, 1).economy, CardId("walk_1")).trip
    assert trip and trip.people == (PLAYER,)


def test_with_the_dog_the_player_and_somebody_else_named_wait_and_two_others_go(made: Catalogue) -> None:
    crew = EffectId("ii-7/r_dog_crew")
    for named, stopped in (((PLAYER, JOHN), {PLAYER, JOHN}), ((JOHN, MARTIN), set[PersonId]())):
        got = party(walking(made, None, named=named, rates=(crew,), more={(Fact.STATE, StateId("dog_is")): "here"}), "walk_1")
        assert ({c.person for c in got.missing if c.why is Why.ALONE}, got.goes) == (stopped, not stopped)


def test_the_party_way_takes_two_more_on_every_walk(made: Catalogue) -> None:
    for way, places in ((None, (4, 4, 3)), ("party", (6, 6, 5)), ("line", (4, 4, 3))):
        loop = walking(made, way)
        assert tuple(party(loop, c).places for c in ("walk_1", "walk_4", "walk_steam")) == places, way
    five = (PLAYER, JOHN, PersonId("elizabeth"), MARTIN, PersonId("edith"))
    trip = state_of(went(walking(made, "party", "walk_4", five), 1).economy, CardId("walk_4")).trip
    assert trip and trip.people == five


def test_a_walk_already_out_keeps_the_party_it_left_with(made: Catalogue) -> None:
    loop = walking(made, None, named=(PLAYER, JOHN, MARTIN))
    out = state_of(went(loop, 1).economy, CardId("walk_1"))
    assert out.trip
    loop.given = told("alone")
    loop.put()
    after = state_of(went(loop, 1).economy, CardId("walk_1"))
    assert after.trip == out.trip and after.chances == out.chances


def test_the_two_walk_rates_are_not_owed_since_the_party_goes_by_them(made: Catalogue) -> None:
    assert all(isinstance(made.cards[c].doer, ByParty) for c in WALKS)
    without = replace(made, effects={k: v for k, v in made.effects.items() if k not in RATES})
    assert owing(without) == owing(made)


def test_davy_with_the_spear_lives_in_town_and_not_at_the_post(made: Catalogue) -> None:
    """`ii-5/r_post_fewer`: both answers that give him the spear move him, and the post counts him only while he is there."""
    offer = made.questions[OfferId("o_spear")]
    answers = [a for a in (*offer.answers, *offer.changes) if a.id == "davy"]
    assert len(answers) == 2 and [a.sets[StateId("davy_is")] for a in answers] == [SetTo("town")] * 2
    post = [c for c in made.crews if c.crew == "post" and c.stretch == "ii-6"]
    (davy,) = [m for c in post for m in c.members if str(getattr(m.who, "person", "")) == "davy"]
    assert isinstance(davy.when, Atom) and davy.when.against == "post"
    without = replace(made, effects={k: v for k, v in made.effects.items() if k != "ii-5/r_post_fewer"})
    assert owing(without) == owing(made)


def test_a_walk_made_alone_takes_one_walkers_food_less_and_the_dog_adds_a_tenth(made: Catalogue) -> None:
    """Both go by who went, so a party's walk must not move."""
    fed = replace(made, cards={**made.cards, CardId("walk_1"): replace(made.cards[CardId("walk_1")], needs={})})
    rates = (EffectId("ii-7/r_way_alone"), EffectId("ii-1/r_walk_eats"), EffectId("ii-7/r_way_alone_save"), EffectId("ii-7/r_dog_nose"))
    rates += tuple(pay.id for pay, _ in fed.cards[CardId("walk_1")].pays)
    for way, named, strips, tenths in (("alone", (PLAYER,), 6, 528), (None, (PLAYER, JOHN), 12, 480)):
        only = replace(fed, effects={r: fed.effects[r] for r in rates}, people={p: (Case(ALWAYS, True),) for p in made.people}, questions={})
        facts = told(way) | {(Fact.SEEN, "I1"): True, (Fact.STATE, StateId("dog_is")): "here"}
        town = Played(send(holding(smoked_strips=99), CardId("walk_1"), named), only, facts).now().town
        card = only.cards[CardId("walk_1")]
        asked, makes = one_round.takes(town, card), one_round.makes(town, card)
        assert (sum(asked.values()), makes[StoreId("charwood")]) == (units(strips), units(tenths) // 10)
