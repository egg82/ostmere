"""The rates that fire: `once` as its `when` first holds, or each time that it comes to hold, and `each` as its card finishes, or with every
load of it (landing.falls_due), after its marks. A card's own
pays come from the story, which reads their `when` after the marks, and go through changes.pay."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from .hands.claims import owe
from .hands.first_shares import start_crews, start_with
from .hands.fresh import answered, hurt_on
from .hands.leaving import owed_by
from .nights.mend import mended
from ..design.cards import Card
from ..design.conditions import Fact
from ..design.effects import Effect
from ..design.scenes.landing import falls_due, last_stage
from ..engine.core.ids import StoreId
from ..engine.core.units import QUANTITY_SCALE
from .changes import admitted, held, shift, unlaid
from .food import STRIPS, is_food, stewed
from .limits.kinds import off_loads, starts
from .loads import brought
from .nights.bound import hauled, lifted as stones_up, lit
from .nights.post import given_back, in_post_meals, noted_taken, sent_fuel
from .plan import town_stores
from .settling.signs import signed
from .shares import WHOLE
from .stages import finished
from .state import CardState, Economy, Trip
from .limits.floors import spare
from .limits.pelts import combed
from .limits.wood import in_dry_wood
from .stores import Town, acts, scaled
from .went import acts_on, as_it_went, walkers


@dataclass(frozen=True)
class Firing:
    """What fires at this instant does, with no time gone."""


def fired(town: Town) -> Economy:
    """All that is due now. A take stops at what is there, and a gift at the room there is."""
    town = replace(town, economy=sent_fuel(town))
    for effect in town.plan.at_once:
        if effect.id not in town.economy.spent and acts(town, effect):
            economy = noted_taken(town, effect, _by(town, effect).economy)
            town = replace(town, economy=replace(economy, spent={**economy.spent, effect.id: 1}))
    town = replace(town, economy=given_back(town))
    for effect in town.plan.owed_anew:
        if effect.id in town.economy.spent and not acts(town, effect):
            spent = {e: n for e, n in town.economy.spent.items() if e != effect.id}
            town = replace(town, economy=replace(town.economy, spent=spent))
    for effect in (*town.plan.owed_once, *town.plan.owed_anew):
        if effect.id not in town.economy.spent and acts(town, effect):
            owed = any(claim.source == effect.id and claim.done_at is None for claim in town.economy.claims)
            economy = town.economy if owed else owe(town, effect)
            town = replace(town, economy=replace(economy, spent={**economy.spent, effect.id: 1}))
    town = replace(town, economy=mended(town))
    for effect in town.plan.first_shares:
        if effect.id not in town.economy.spent and acts(town, effect):
            town = replace(town, economy=start_with(town, effect))
    town = replace(town, economy=start_crews(town))
    for ident, state in tuple(town.economy.cards.items()):
        if state.owed:
            was = town.economy
            town = _with(town, town.plan.catalogue.cards[ident], state)
            if between_loads(town, town.plan.catalogue.cards[ident], state.stage):  # the rest waits for the card's end
                town = replace(town, economy=brought.gained(was, town.economy, town.plan.catalogue.cards[ident]))
                town = replace(town, economy=replace(town.economy, cards={**town.economy.cards, ident: replace(town.economy.cards[ident], owed=False)}))
                continue
            went = replace(town, facts=as_it_went(town, ident, state.last_trip, state.settings))
            town = replace(town, economy=stones_up(went, town.plan.catalogue.cards[ident]))
            town = replace(town, economy=hauled(town))
            town = replace(town, economy=lit(replace(went, economy=town.economy), state.settings))
            economy = hurt_on(town, ident) if state.harmed else town.economy
            cards = {**economy.cards, ident: replace(economy.cards[ident], owed=False, harmed=False)}
            town = replace(town, economy=brought.gained(was, replace(economy, cards=cards), town.plan.catalogue.cards[ident]))
    town = replace(town, economy=hauled(town))
    town = replace(town, economy=lit(town))
    town = replace(town, economy=combed(town))
    for ident, state in tuple(town.economy.cards.items()):
        if state.pile and finished(state, town.plan.catalogue.cards[ident]):
            town = replace(town, economy=unlaid(town, ident))
        elif (n := state.pile.get(STRIPS)) and STRIPS not in stewed(town, ident, {STRIPS: n}):
            town = replace(town, economy=unlaid(town, ident, STRIPS))
    return answered(town)


def between_loads(town: Town, card: Card, stage: int) -> bool:
    """`stage` was one of the card's loads and not the end of it, and something comes with each."""
    return not last_stage(card, stage) and any(falls_due(card, e, None, stage, False) for e in town.plan.with_card.get(card.id, ()))


def comes_with(town: Town, card: Card, at: int, last: bool) -> Mapping[StoreId, int]:
    """What the rates that fire as that stage finishes would put in each store, before its room limits it, whoever goes."""
    out = dict[StoreId, int]()
    for effect in town.plan.with_card.get(card.id, ()):
        if not falls_due(card, effect, None, at, last) or effect.as_they_leave or effect.walkers or effect.person or starts(effect) or is_food(card, effect) or not acts(town, effect) or signed(effect) < 0:
            continue
        for store in town_stores(effect):
            out[store] = out.get(store, 0) + int(signed(effect) * scaled(town, effect, store) * QUANTITY_SCALE)
    return out


def _with(town: Town, card: Card, state: CardState) -> Town:
    trip, last = state.trip or state.last_trip, not between_loads(town, card, state.stage)
    went = replace(town, facts=as_it_went(town, card.id, trip, state.settings))
    folded = {e.id for pay, _ in card.pays for e in off_loads(town.plan.catalogue).get(pay.id, ())}
    for effect in town.plan.with_card.get(card.id, ()):
        gone = trip is not None and effect.as_they_leave
        if falls_due(card, effect, None, state.stage, last) and effect.id not in folded and not gone and not is_food(card, effect) and acts_on(went, effect, trip):
            town = _by(town, effect, walkers(effect, card.id, trip, state.before), card.comes_again)
    return town


def taken_along(town: Town, card: Card, trip: Trip) -> Economy:
    """What goes with a party that has just left and paid."""
    leaving = replace(town, facts=as_it_went(town, card.id, trip, trip.settings))
    for effect in town.plan.with_card.get(card.id, ()):
        if effect.as_they_leave and acts_on(leaving, effect, trip):
            town = _by(town, effect, walkers(effect, card.id, trip, {}), card.comes_again)
    for effect in town.plan.owed_leaving.get(card.id, ()):
        stayer = leaving.facts.value((Fact.STATE, place)) if (place := effect.in_place_of) else None
        if acts_on(leaving, effect, trip) and owed_by(effect, card, trip, stayer):
            town = replace(town, economy=owe(town, replace(effect, each=())))
    return town.economy


def _by(town: Town, effect: Effect, times: Fraction = WHOLE, again: bool = False) -> Town:
    effect = in_post_meals(town, in_dry_wood(town, effect))
    for store in town_stores(effect):
        there = held(town, store)
        if starts(effect) and store in town.economy.stores:
            continue
        by = int(times * signed(effect) * scaled(town, effect, store) * QUANTITY_SCALE)
        least = -there.stock if effect.past_floor else -spare(town, store)
        by = max(by, least)
        if by > 0:
            by = admitted(town, store, by, again)
        if effect.out_of:  # Carried over from another store (EN130's tank from the reserve): no more than is there.
            by = min(by, held(town, effect.out_of).stock)
            town = replace(town, economy=shift(town, effect.out_of, -by))
        town = replace(town, economy=shift(town, store, by))
    return town
