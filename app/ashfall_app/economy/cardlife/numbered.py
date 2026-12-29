"""What the sheets make of how often a card was done."""
from collections.abc import Iterator, Mapping

from ...design.catalogue import Catalogue
from ...design.compile.checks_names import atoms, conditions
from ...design.conditions import Fact
from ...design.effects import CardTarget, Per
from ...design.records import OnStage
from ...engine.core.ids import CardId

NOT_BY_COUNT = (Per.HAND_HOUR, Per.EACH)
"""Of these, `each` names the card that is worked or finishes, and not how often it was."""


def numbered(made: Catalogue) -> Mapping[CardId, int | None]:
    """By card, the highest count that something has a number for: past it, one more changes no answer. None where each one counts. A card
    that isn't here is asked about by nothing."""
    out: dict[CardId, int | None] = {}
    for card, n in _numbers(made):
        was = out.get(card, 0)
        out[card] = None if n is None or was is None else max(was, n)
    return out


def _numbers(made: Catalogue) -> Iterator[tuple[CardId, int | None]]:
    for when, _ in conditions(made):
        for atom in atoms(when):
            if atom.fact is Fact.STAGE:
                yield CardId(atom.name), atom.against if isinstance(atom.against, int) else None
    for card, stages in made.dated.items():
        yield card, max(stages)
    for beat in made.beats.values():
        if isinstance(beat.lands, OnStage):
            yield beat.lands.card, beat.lands.stage
    for effect in made.effects.values():
        if effect.per not in NOT_BY_COUNT:
            yield from ((target.card, None) for target in effect.each if isinstance(target, CardTarget))
