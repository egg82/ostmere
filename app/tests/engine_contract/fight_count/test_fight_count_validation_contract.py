"""Who may make a fighting trip's count (engine/design/fights.txt, "A fighting trip's count" and "Tally stores"): the card's
fight, and the outcome of a card with no fight. Every other maker is refused, each paired with the control that makes a
spare store the same way and is valid. Written blind from that part alone."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, ActionId, AfterTime, AnswerDef, AnswerId, Amount, CardDef, CardId, Flow, InvalidRulesError, OfferDef,
    OfferId, Outcome, Rules, StandingDef, StoreId, TriggerDef, TriggerId, per_hour, validate_rules,
)
from fight_count_world import COUNT, SPARE, kills, counted, with_town, town

type Edit = Callable[[StoreId], Callable[[Rules], Rules]]


def raid_fight(**kw: object) -> Edit:
    def make(store: StoreId) -> Callable[[Rules], Rules]:
        def edit(r: Rules) -> Rules:
            a = r.standing[0]
            assert a.fight is not None
            return replace(r, standing=(replace(a, fight=replace(a.fight, **{k: (v if v != "store" else store) for k, v in kw.items()})),))
        return edit
    return make


def raid_amounts(field: str) -> Edit:
    def make(store: StoreId) -> Callable[[Rules], Rules]:
        def edit(r: Rules) -> Rules:
            a = r.standing[0]
            assert a.fight is not None
            return replace(r, standing=(replace(a, fight=replace(a.fight, **{field: (Amount(store, Q),)})),))
        return edit
    return make


def standing_flow(store: StoreId) -> Callable[[Rules], Rules]:
    return lambda r: replace(r, standing=(*r.standing, StandingDef(ActionId("tick"), makes=(Flow(store, per_hour(1)),))))


def trigger_outcome(store: StoreId) -> Callable[[Rules], Rules]:
    t = TriggerDef(TriggerId("t"), AfterTime(5), Outcome(stores=(Amount(store, Q),)))
    return lambda r: replace(r, triggers=(t,))


def answer_outcome(store: StoreId) -> Callable[[Rules], Rules]:
    o = OfferDef(OfferId("ask"), (AnswerDef(AnswerId("yes"), Outcome(stores=(Amount(store, Q),))), AnswerDef(AnswerId("no"), Outcome())))
    return lambda r: replace(r, offers=(o,))


def card_finished(store: StoreId) -> Callable[[Rules], Rules]:
    c = CardDef(CardId("once"), 10, cap=1, finished=Outcome(stores=(Amount(store, Q),)))
    return lambda r: replace(r, cards=(*r.cards, c))


def trip_finished(store: StoreId) -> Callable[[Rules], Rules]:
    return lambda r: replace(r, cards=(replace(r.cards[0], cap=None, finished=Outcome(stores=(Amount(store, Q),))), *r.cards[1:]))


def trip_outcome(store: StoreId) -> Callable[[Rules], Rules]:
    def edit(r: Rules) -> Rules:
        c = r.cards[0]
        return replace(r, cards=(replace(c, outcome=Outcome(stores=(*c.outcome.stores, Amount(store, Q)))), *r.cards[1:]))
    return edit


def trip_flow(store: StoreId) -> Callable[[Rules], Rules]:
    def edit(r: Rules) -> Rules:
        c = r.cards[0]
        return replace(r, cards=(replace(c, makes=(*c.makes, Flow(store, per_hour(1)))), *r.cards[1:]))
    return edit


def second_trip(store: StoreId) -> Callable[[Rules], Rules]:
    def edit(r: Rules) -> Rules:
        c = r.cards[0]
        assert c.fight is not None
        return replace(r, cards=(*r.cards, replace(c, id=CardId("trip2"), outcome=Outcome(), makes=(), fight=replace(c.fight, fought=store, lost=StoreId("lost2")))))
    return edit


# Each way to make the count other than the card's own fight, and which MUTANTS row accepting it is.
MAKERS: dict[str, tuple[Edit, int]] = {
    "another fight's fought": (raid_fight(fought="store"), 8),
    "another fight's lost": (raid_fight(lost="store"), 8),
    "another fight's loses": (raid_amounts("loses"), 8),
    "another fight's wounds": (raid_amounts("wounds"), 8),
    "a standing action's flow": (standing_flow, 5),
    "a trigger's outcome": (trigger_outcome, 3),
    "an answer's outcome": (answer_outcome, 6),
    "a card's finished (no fight)": (card_finished, 7),
    "the fighting card's own finished": (trip_finished, 7),
    "the fighting card's own outcome": (trip_outcome, 11),
    "the fighting card's own flow": (trip_flow, 11),
}


def base() -> Rules:
    """The trip, the standing raid (its own tallies) and a spare store for the controls; the raid's lost store apart."""
    return counted()


def test_the_base_world_is_valid_and_names_the_count_as_the_cards_fought():
    r = base()
    validate_rules(r)
    assert r.cards[0].fight is not None and r.cards[0].fight.fought == COUNT


@kills(4)
def test_a_fight_card_may_name_a_count_as_its_fought():
    validate_rules(base())
    validate_rules(with_town(base()))


@pytest.mark.parametrize("name", [pytest.param(n, marks=kills(row)) for n, (_, row) in MAKERS.items()])
def test_each_other_maker_of_the_count_is_refused_and_the_same_maker_of_a_spare_store_is_not(name: str):
    make, _ = MAKERS[name]
    validate_rules(make(SPARE)(base()))
    with pytest.raises(InvalidRulesError):
        validate_rules(make(COUNT)(base()))


@kills(12)
def test_a_second_fight_may_not_share_the_count():
    validate_rules(second_trip(SPARE)(base()))
    with pytest.raises(InvalidRulesError):
        validate_rules(second_trip(COUNT)(base()))


@kills(10)
def test_a_card_with_no_fight_may_add_to_it_and_two_such_cards_may():
    r = with_town(base())
    validate_rules(r)
    validate_rules(replace(r, cards=(*r.cards, replace(town(), id=CardId("town2")))))
