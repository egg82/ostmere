"""Scenes that land on a card's stage: what stops the build (EN20) and whom such a scene doesn't wait for (EN19)."""
from collections.abc import Iterable, Iterator

from ...engine.core.ids import CardId
from ..cards import Card
from ..catalogue import Catalogue
from ..conditions import Condition, Fact, Facts, Name
from ..effects import CardTarget, Effect, Per
from ..evaluate import reads
from ..ids import StateId
from ..records import Beat, OnStage


def landing(catalogue: Catalogue, card: CardId, stage: int) -> tuple[Beat, ...]:
    """The scenes on that stage, in story order."""
    here = OnStage(card, stage)
    return tuple(b for b in catalogue.beats.values() if b.lands == here)


def stops(catalogue: Catalogue, card: Card, stage: int, facts: Facts) -> bool:
    """With `stage` stages up, no more go up until every scene on this one has been seen or dropped. What is carried to it piles up
    beside it. Nothing stops a card that is finished or that has no stages."""
    return card.stages is not None and stage < card.stages and any(
        not facts.value((Fact.SEEN, b.id)) and not facts.value((Fact.DROPPED, b.id))
        for b in landing(catalogue, card.id, stage))


def stage_name(card: CardId, stage: int) -> str:
    """What `Fact.DAYS` asks for the day of one stage by."""
    return f"{card}@{stage}"


def last_stage(card: Card, stage: int) -> bool:
    """The card is finished with this one, as an unlimited card is each time."""
    return card.stages is None or stage >= card.stages


def reached(card: Card, stage: int, facts: Facts) -> bool:
    if card.stages is None:
        return facts.value((Fact.DAYS, card.id)) is not None
    return int(str(facts.value((Fact.STAGE, card.id)) or 0)) >= stage


def works_past(catalogue: Catalogue, beat: Beat, card: Card, facts: Facts) -> bool:
    """Whoever is on `card` may be in `beat`: it lands there, or a stage still to come needs it to have been seen."""
    if isinstance(beat.lands, OnStage) and beat.lands.card == card.id:
        return True
    ahead = (when for stage, when in card.needs.items() if not reached(card, stage, facts))
    return (Fact.SEEN, beat.id) in read_through(catalogue, ahead)


def read_through(catalogue: Catalogue, whens: Iterable[Condition]) -> frozenset[Name]:
    """Every name those read, by itself or through the rule of a state they read, however many states deep."""
    found, todo = set[Name](), [name for when in whens for name in reads(when)]
    while todo:
        name = todo.pop()
        if name not in found:
            found.add(name)
            todo += _rule_reads(catalogue, name)
    return frozenset(found)


def _rule_reads(catalogue: Catalogue, name: Name) -> Iterator[Name]:
    state = catalogue.states.get(StateId(name[1])) if name[0] is Fact.STATE else None
    if state is not None:
        for case in state.rule or ():
            yield from reads(case.when)


def falls_due(card: Card, effect: Effect, stage: int | None, at: int, last: bool) -> bool:
    """What is paid or moved for each load or stage of the card comes with every one, and all else at the stage named or the last."""
    if stage is not None:
        return stage == at
    return last or effect.per is Per.EACH and not effect.at_end and CardTarget(card.id) in effect.each
