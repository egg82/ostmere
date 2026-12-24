"""The counts the goal stands beside: each scene that waits on a count and on nothing else."""
from ....design.cards import AddTo, Card
from ....design.conditions import Atom, Fact, Op
from ....design.ids import StateId
from ..desk import Desk


def counted(d: Desk) -> tuple[tuple[int, int], ...]:
    """(have, of) for each, from when a card that adds to it is on the page or some of it is had."""
    story = d.save.story
    out: list[tuple[int, int]] = []
    for beat in d.catalogue.beats.values():
        when = beat.when
        if beat.id in story.seen or beat.stretch not in story.opened or not isinstance(when, Atom):
            continue
        if when.fact is not Fact.STATE or when.op is not Op.AT_LEAST or not isinstance(when.against, int):
            continue
        state = StateId(when.name)
        have = story.states.get(state, d.catalogue.states[state].start)
        if isinstance(have, int) and (have > 0 or any(_adds(card, state) for card in d.cards)):
            out.append((min(have, when.against), when.against))
    return tuple(out)


def _adds(card: Card, state: StateId) -> bool:
    return any(isinstance(sets.get(state), AddTo) for sets in (*(m.sets for m in card.marks), *(o.sets for o in card.outcomes)))
