"""Where a goal, what is waiting and a note lead, while the thing they lead to is on screen (SC2; format.md, `leads`)."""
from collections.abc import Collection
from dataclasses import dataclass

from ...design.parts.tap import Lead, LeadTo
from ..drawn import PlaceView
from ..told import Beside, LinkTo
from ..views.choices import CardView, QuestionView
from ..work import ScreenView

TO = {LeadTo.CARD: LinkTo.CARD, LeadTo.OFFER: LinkTo.QUESTION, LeadTo.PLACE: LinkTo.PLACE, LeadTo.TAB: LinkTo.TAB}


@dataclass(frozen=True)
class OnScreen:
    there: Collection[tuple[LinkTo, str]]

    def led(self, lead: Lead | None) -> Beside | None:
        if lead is None or (TO[lead.to], lead.id) not in self.there:
            return None
        return Beside(TO[lead.to], lead.id)


NOWHERE = OnScreen(())
"""For a reader of the words alone."""


def on_screen(cards: tuple[CardView, ...], asked: tuple[QuestionView, ...], places: tuple[PlaceView, ...], screens: tuple[ScreenView, ...]) -> OnScreen:
    """A card is on the work page, or at the place it stands at."""
    pages = {p.place for p in places}
    there: set[tuple[LinkTo, str]] = {(LinkTo.PLACE, p) for p in pages}
    there |= {(LinkTo.QUESTION, q.question) for q in asked}
    there |= {(LinkTo.CARD, c.card) for c in cards if c.group is not None or c.place in pages}
    there |= {(LinkTo.TAB, s.screen.value) for s in screens}
    return OnScreen(there)
