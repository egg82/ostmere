"""What a picture needs of the save beyond the facts, and where it looks (SC61)."""
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER, PersonId
from ...economy.stages import finished, under_way
from ...economy.state import Economy
from ...engine.core.ids import CardId
from ...story.state import Since, Story
from ..drawn import FigureView, FocusView


@dataclass(frozen=True)
class Now:
    scene: Collection[PersonId] = ()
    """Who is in the playing scene."""
    running: Collection[CardId] = ()
    """The cards somebody is working on in town."""
    asked: Sequence[Collection[PersonId]] = ()
    """Who each open question names, the newest question first."""
    built: Sequence[CardId] = ()
    """The finished builds, the newest first."""


def now_of(catalogue: Catalogue, story: Story, economy: Economy) -> Now:
    def newest(when: Since | None) -> tuple[int, int]:
        return (when.dawn, when.visited) if when else (-1, -1)

    running = [card for card, state in economy.cards.items()
               if card in catalogue.cards and under_way(state) and state.trip is None
               and (state.ends is not None or (state.work is not None and state.work.rate > 0))]
    built = [card for card, state in economy.cards.items() if card in catalogue.cards and finished(state, catalogue.cards[card])]
    asked = sorted(reversed([*story.asked.items()]), key=lambda one: newest(one[1].first), reverse=True)
    return Now(catalogue.beats[story.unshown[0].beat].who if story.unshown else (), tuple(running),
               tuple(catalogue.questions[offer].who for offer, _ in asked if offer in catalogue.questions),
               tuple(sorted(built, key=lambda card: newest(story.since.get(card)), reverse=True)))


def focus(now: Now, figures: Sequence[FigureView], builds: Sequence[tuple[int, int]]) -> FocusView | None:
    """Whom the playing scene or else the newest open question names, else the newest finished build in this picture, else the
    player. `builds` are where those are, the newest first."""
    at = {figure.person: (figure.x, figure.y) for figure in figures}
    for names in (now.scene, *now.asked):
        for person in names:
            if person in at:
                return FocusView(*at[person])
    spot = next(iter(builds), at.get(PLAYER))
    return None if spot is None else FocusView(*spot)
