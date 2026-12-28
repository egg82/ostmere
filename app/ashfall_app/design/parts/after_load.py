"""Hours that a card's places give on the day after each of its loads comes home (1059, 1070), and the stages whose day a rate counts from."""
from collections.abc import Iterable, Iterator, Mapping

from ...engine.core.ids import CardId
from ..cards import ByCrew, Card
from ..effects import CardTarget, Do, Effect, On, Per


def load_card(effect: Effect) -> CardId | None:
    """Such a rate takes hours for each load of one card, of those who work it."""
    if effect.on is On.HOURS and effect.op is Do.TAKE and effect.per is Per.EACH and len(effect.each) == 1 and effect.reaches == effect.each:
        return effect.each[0].card if isinstance(effect.each[0], CardTarget) else None
    return None


def filled(effect: Effect, cards: Mapping[CardId, Card], on_crew: int) -> int:
    """How many shares of the rate the crew splits: of a load's, one for each of its card's places that is filled."""
    if not (card := load_card(effect)):
        return 1
    doer = cards[card].doer
    assert isinstance(doer, ByCrew) and doer.slots is not None, f"{effect.id} is for each place of a card that has none"
    return min(doer.slots, on_crew)


def staged(effects: Iterable[Effect], cards: Mapping[CardId, Card]) -> Iterator[tuple[CardId, frozenset[int]]]:
    """Every stage of a card that a rate waits by (`after`) or reads the loads of."""
    for effect in effects:
        waited = effect.after.card if effect.after and effect.after.card and CardTarget(effect.after.card) in effect.each else None
        if card := waited or load_card(effect):
            stages = cards[card].stages
            assert stages is not None, f"{effect.id} counts the stages of a card that has no last one"
            yield card, frozenset(range(1, stages + 1))
