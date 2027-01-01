"""What a notice can tell of while the player is away: what finished, and how things stand."""
from collections.abc import Iterable
from enum import StrEnum

from ...design.catalogue import Catalogue
from ...design.opening.needs import Tone
from ...economy.hands.bar import nothing_to_do
from ...economy.stages import of_every_day, unlisted
from ...economy.state import Finished
from ..known import Seam
from ..save import Save
from ..show.desk import desk
from ..show.head import felt


class News(StrEnum):
    STORY = "story"
    """A scene or a question that the player hasn't seen."""
    TRIP = "trip"
    PROJECT = "project"
    HANDS = "hands"
    COLD = "cold"
    HUNGRY = "hungry"


STANDS = frozenset({News.HANDS, News.COLD, News.HUNGRY})
"""True for a while, and over when it is no longer."""


def finished(over: Iterable[Finished], catalogue: Catalogue) -> frozenset[News]:
    return frozenset(news for each in over if (news := _of(each, catalogue)) is not None)


def _of(over: Finished, catalogue: Catalogue) -> News | None:
    """A job that a party went out on is a trip, and never a project too. One that goes again by itself has no last time."""
    card = catalogue.cards[over.card]
    if over.trip is not None and not card.at_share:
        return News.TRIP if over.last or card.home_between else None
    if not over.last or card.stages is None or card.between is not None or of_every_day(card) or unlisted(card):
        return None
    return News.PROJECT


def stands(save: Save, catalogue: Catalogue) -> frozenset[News]:
    """What holds in the save as it is."""
    d = desk(save, catalogue, Seam())
    needs = {News.COLD if need.tone is Tone.COLD else News.HUNGRY for need in felt(d) if need.tone is not Tone.TIRED}
    return frozenset(needs | ({News.HANDS} if nothing_to_do(d.at.town, d.at.workers, d.at.table) else set()))
