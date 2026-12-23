"""The rates that fire: `once` as its `when` first holds, and `each` as its card finishes, after its marks. A card's own
pays come from the story, which reads their `when` after the marks, and go through changes.pay."""
from dataclasses import replace

from ..design.cards import Card
from ..design.effects import Effect
from ..engine.core.units import QUANTITY_SCALE
from .cards import as_it_went
from .changes import held, shift
from .plan import signed, town_stores
from .state import CardState, Economy
from .stores import Town, acts, scaled


def fired(town: Town) -> Economy:
    """All that is due now. A take stops at what is there, and a gift at the room there is."""
    for effect in town.plan.at_once:
        if effect.id not in town.economy.spent and acts(town, effect):
            town = _by(town, effect)
            economy = town.economy
            town = replace(town, economy=replace(economy, spent={**economy.spent, effect.id: 1}))
    for ident, state in tuple(town.economy.cards.items()):
        if state.owed:
            town = _with(town, town.plan.catalogue.cards[ident], state)
            economy = town.economy
            cards = {**economy.cards, ident: replace(economy.cards[ident], owed=False)}
            town = replace(town, economy=replace(economy, cards=cards))
    return town.economy


def _with(town: Town, card: Card, state: CardState) -> Town:
    went = replace(town, facts=as_it_went(town, card.id, state.last_trip, state.settings))
    for effect in town.plan.with_card.get(card.id, ()):
        if acts(went, effect):
            town = _by(town, effect)
    return town


def _by(town: Town, effect: Effect) -> Town:
    for store in town_stores(effect):
        by, there = int(signed(effect) * scaled(town, effect, store) * QUANTITY_SCALE), held(town, store)
        by = max(by, -there.stock) if there.room is None else max(-there.stock, min(by, there.room))
        town = replace(town, economy=shift(town, store, by))
    return town
