"""The counts the goal stands beside: each scene of the opening that waits on a count, with everything else in its `when`
holding now (ruling 580)."""
from collections.abc import Iterator

from ....design.cards import AddTo, Card
from ....design.conditions import Atom, Condition, Fact, Join, Op
from ....design.ids import OPENING, StateId
from ..desk import Desk


def counted(d: Desk) -> tuple[tuple[int, int], ...]:
    """(have, of) for each, from when a card that adds to it is on the page or some of it is had."""
    story = d.save.story
    out: list[tuple[int, int]] = []
    for beat in d.catalogue.beats.values():
        if beat.id in story.seen or beat.stretch != OPENING or OPENING not in story.opened:
            continue
        parts = tuple(_parts(beat.when))
        for at, part in enumerate(parts):
            if not isinstance(part, Atom) or part.fact is not Fact.STATE or part.op is not Op.AT_LEAST or not isinstance(part.against, int):
                continue
            state = StateId(part.name)
            have = story.states.get(state, d.catalogue.states[state].start)
            if (isinstance(have, int) and all(d.facts.holds(other) for other in parts[:at] + parts[at + 1:])
                    and (have > 0 or any(_adds(card, state) for card in d.cards))):
                out.append((min(have, part.against), part.against))
    return tuple(out)


def _parts(when: Condition) -> Iterator[Condition]:
    """What must all hold: the compiler joins the sheet's own `when` with the stretch's, so one `&` may stand inside another."""
    if isinstance(when, Join) and when.every:
        for part in when.parts:
            yield from _parts(part)
    else:
        yield when


def _adds(card: Card, state: StateId) -> bool:
    return any(isinstance(sets.get(state), AddTo) for sets in (*(m.sets for m in card.marks), *(o.sets for o in card.outcomes)))
