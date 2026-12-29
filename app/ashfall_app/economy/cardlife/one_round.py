"""What a card takes and gives, for its row on Tasks (SC23): in one round, a stage of a job or the bar of a line, or for a line with
no bar in an hour."""
import math
from collections.abc import Mapping
from dataclasses import replace

from ...design.cards import ByParty, Card
from ...design.evaluate import first
from ...design.scenes.landing import falls_due, last_stage
from ..cards import asks, goes_now, state_of
from ..changes import gain
from ..food import noted
from ..fires import comes_with
from ..limits.floors import spare
from ..loads.laying import brings, price
from ..loads.lying import by_load
from ..needs.felt import by_hand
from ..hands.line_runs import makes_of, price_of, rest_of, whole
from ..placing.could import hour_on
from ..skills.tops import faster
from ..stages import goes_on, under_way
from ..state import CardState
from ..stores import Town, acts, line_use
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE


def takes(town: Town, card: Card) -> Mapping[StoreId, int]:
    """In engine units. Of a bar that is begun, what is left to take. Nothing for a job under way, which paid as it started, and for a line
    whose record has no work for a bar."""
    if by_load(card):
        return price(card)
    if card.standing:
        return {store: n for store, n in price_of(town, card.id).items() if n}
    return {} if under_way(state_of(town.economy, card.id)) else asks(town, card, goes_now(town, card))


def laid(town: Town, card: Card) -> Mapping[StoreId, int]:
    """What of that lies in the job's pile, so that the stores don't pay it again."""
    pile = state_of(town.economy, card.id).pile
    return {store: min(n, pile[store]) for store, n in takes(town, card).items() if pile.get(store)}


def towards(town: Town, state: CardState, store: StoreId) -> int | None:
    """What the pile and the store hold towards it. None: nobody has counted."""
    pile = state.pile.get(store, 0)
    return pile + spare(town, store) if pile or store in town.economy.stores else None


def makes(town: Town, card: Card) -> Mapping[StoreId, int]:
    """In engine units, before the room there is limits it: what is sure to come as the round ends, as things are now. What hangs on
    how it ends, or on who comes back, isn't in it."""
    if by_load(card):
        return brings(card)
    if card.standing:
        return {store: n for store, n in makes_of(town, rest_of(town.economy, card.id)).items() if n}
    state = state_of(town.economy, card.id)
    town = replace(town, economy=noted(town, card, lambda: state.paid if state.trip else takes(town, card)))
    if not state.trip and (would := goes_now(town, card)):
        town = replace(town, economy=replace(town.economy, cards={**town.economy.cards, card.id: replace(state, trip=would)}))
    at = state.stage + 1
    last = last_stage(card, at)
    out = dict(gain(town, tuple(e for e, stage in card.pays if falls_due(card, e, stage, at, last) and town.facts.holds(e.when))))
    for more in ({s: int(n * QUANTITY_SCALE) for s, n in card.brings.items()} if last else {}, comes_with(town, card, at, last)):
        for store, n in more.items():
            out[store] = out.get(store, 0) + n
    return {store: n for store, n in out.items() if n > 0}


def an_hour(town: Town, card: Card) -> tuple[Mapping[StoreId, int], Mapping[StoreId, int]] | None:
    """What an hour of work takes and makes, in engine units, or for a card that works by itself what it does in one. It goes by no share
    of a mix. None for a card that has a round, and nothing while the line is closed."""
    return None if card.standing is None or by_load(card) or whole(town, card) else _line_hour(town, card)


def round_by_hour(town: Town, card: Card) -> tuple[Mapping[StoreId, int], Mapping[StoreId, int]] | None:
    """What a round takes and makes by the hour, for a job that has a round and never ends: the round's amounts over the hours it lasts,
    with the hands and the skill's pace that a mix works it at. None for a job that ends, one without a round, and a party's."""
    if not goes_on(card) or by_load(card) or isinstance(card.doer, ByParty):
        return None
    if card.standing:
        return _line_hour(town, card) if whole(town, card) else None   # a bar's amounts over its hours come to what an hour of the line does
    if not (round_hh := first(card.work_hh, town.facts.holds)):
        return None
    hands = hour_on(town, card.id)
    by = hands * faster(card, town.facts, town.economy.skills, town.plan.catalogue.effects, town.plan.paced) / round_hh
    made = {store: int(n * by) for store, n in makes(town, card).items()}
    for store, n in by_hand(e for e in town.plan.catalogue.by_hand.get(card.id, ()) if acts(town, e)):
        made[store] = made.get(store, 0) + int(n * hands * QUANTITY_SCALE)
    return {store: math.ceil(n * by) for store, n in asks(town, card, None).items()}, made


def _line_hour(town: Town, card: Card) -> tuple[Mapping[StoreId, int], Mapping[StoreId, int]]:
    use = line_use(town, card, True)
    if use is None:
        return {}, {}
    hands = hour_on(town, card.id) if use.worked else 1
    made = dict(use.makes)
    for store, n in by_hand(e for e in town.plan.catalogue.by_hand.get(card.id, ()) if use.worked and acts(town, e)):
        made[store] = made.get(store, 0) + n
    takes = {store: math.ceil(n * hands * QUANTITY_SCALE) for store, n in use.takes if n}
    return takes, {store: int(n * hands * QUANTITY_SCALE) for store, n in made.items() if n}
