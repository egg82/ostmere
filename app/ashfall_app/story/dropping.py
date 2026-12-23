"""The scenes that waited as a stretch that `drops_waiting` opened (ruling 340): which go, and which may wait again."""
from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Facts
from ..design.ids import BeatId, StretchId
from ..design.records import Beat, OnStage
from ..engine.core.ids import CardId
from .state import Story


def waiting(catalogue: Catalogue, facts: Facts, story: Story, opening: frozenset[StretchId]) -> frozenset[BeatId]:
    """Every scene of an earlier stretch that waits as `opening` opens, a hush or not: its own `when` holds, it isn't seen or it
    repeats, and it isn't on a stage of a card that is still on screen."""
    before = max((s.order for s in catalogue.stretches if s.id in opening and s.drops_waiting), default=None)
    if before is None:
        return frozenset()
    order = {s.id: s.order for s in catalogue.stretches}
    return frozenset(b.id for b in catalogue.beats.values()
                     if order[b.stretch] < before and (b.repeats or b.id not in story.seen) and facts.holds(b.when)
                     and not _card_stays(catalogue, facts, b))


def still_dropped(catalogue: Catalogue, facts: Facts, dropped: frozenset[BeatId]) -> frozenset[BeatId]:
    """One that repeats waits again the next time its `when` comes to hold, so it leaves as soon as that is false."""
    return frozenset(b for b in dropped if not catalogue.beats[b].repeats or facts.holds(catalogue.beats[b].when))


def _card_stays(catalogue: Catalogue, facts: Facts, beat: Beat) -> bool:
    return isinstance(beat.lands, OnStage) and _on_screen(catalogue, facts, beat.lands.card)


def _on_screen(catalogue: Catalogue, facts: Facts, card: CardId) -> bool:
    """Not finished or taken over, and open or with somebody gone on it."""
    if facts.value((Fact.DONE, card)) or any(facts.holds(when) for when in catalogue.taken_by.get(card, ())):
        return False
    return bool(facts.value((Fact.SENT, card))) or facts.holds(catalogue.cards[card].when)
