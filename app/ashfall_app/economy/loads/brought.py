"""What an ended trip put in the stores, for the page to show under its words. It is kept in `Economy.tallies`, one number by card, the
time the trip ended and the store, so that a save still opens on a build that doesn't know it."""
from collections.abc import Mapping, Set
from dataclasses import replace

from ...design.cards import ByParty, Card
from ...design.catalogue import Catalogue
from ...design.ids import EffectId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId, StoreId
from ..changes import admitted, in_piles, shift
from ..state import Economy
from ..stores import Town, amount_in

PREFIX = "brought:"

_PAYS: Same[Mapping[EffectId, Card]] = Same()


def _stem(card: CardId, at: int) -> str:
    return f"{PREFIX}{card}:{at}:"


def of(tallies: Mapping[str, int], card: CardId, at: int) -> tuple[tuple[StoreId, int], ...]:
    stem = _stem(card, at)
    return tuple(sorted((StoreId(name.removeprefix(stem)), n) for name, n in tallies.items() if name.startswith(stem)))


def _went_in(economy: Economy, card: Card, moved: Mapping[StoreId, int]) -> Economy:
    """`moved` added to what the trip that ends now has brought. The same economy for a job that is no trip, and where nothing came."""
    if not isinstance(card.doer, ByParty):
        return economy
    stem, tallies = _stem(card.id, economy.time), economy.tallies
    more = {stem + store: tallies.get(stem + store, 0) + n for store, n in moved.items() if n > 0}
    return replace(economy, tallies={**tallies, **more}) if more else economy


def taken(town: Town, card: Card, brings: Mapping[StoreId, int]) -> Economy:
    """What the card brings by itself put in, as far as there is room for it."""
    for store, n in brings.items():
        fits = admitted(town, store, n, card.comes_again)
        town = replace(town, economy=_went_in(shift(town, store, fits), card, {store: fits}))
    return town.economy


def paid(catalogue: Catalogue, economy: Economy, effect: EffectId, moved: Mapping[StoreId, int]) -> Economy:
    """One of a card's pays has moved this. Any other effect of the story's changes nothing here."""
    cards = _PAYS.of(catalogue, lambda: {pay.id: card for card in catalogue.cards.values() for pay, _ in card.pays})
    card = cards.get(effect)
    return economy if card is None else _went_in(economy, card, moved)


def gained(was: Economy, now: Economy, card: Card, only: StoreId | None = None) -> Economy:
    """`now`, with what its stores and the open builds' piles hold over what `was` held, as brought by the card."""
    stores = now.stores if only is None else (only,)
    return _went_in(now, card, {s: amount_in(now, s) + in_piles(now, s) - amount_in(was, s) - in_piles(was, s) for s in stores})


def pruned(economy: Economy, ends: Set[tuple[CardId, int]]) -> Economy:
    """Without what was kept for a trip that the save no longer tells of. `ends`: each finish it still has, by card and time."""
    stems = tuple(_stem(card, at) for card, at in ends)
    tallies = {name: n for name, n in economy.tallies.items() if not name.startswith(PREFIX) or name.startswith(stems)}
    return economy if len(tallies) == len(economy.tallies) else replace(economy, tallies=tallies)
