"""Where a goal, what is waiting and a note lead, while the thing they lead to is on screen (SC2; format.md, `leads`)."""
from collections.abc import Collection
from dataclasses import dataclass

from ...design.opening.opens import PagePart
from ...design.parts.tap import Lead, LeadTo
from ..drawn import PersonView, PlaceView
from ..screen import StoreView
from ..told import Beside, LinkTo, OpenView
from ..views.choices import CardView, QuestionView
from ..work import ScreenView

TO = {LeadTo.CARD: LinkTo.CARD, LeadTo.OFFER: LinkTo.QUESTION, LeadTo.PLACE: LinkTo.PLACE, LeadTo.TAB: LinkTo.TAB}


@dataclass(frozen=True)
class OnScreen:
    there: Collection[tuple[LinkTo, str]]

    def led(self, lead: Lead | None) -> Beside | None:
        if lead is None:
            return None
        to = TO[lead.to]
        return next((Beside(to, i) for i in lead.ids if (to, i) in self.there), None)


NOWHERE = OnScreen(())
"""For a reader of the words alone."""


def rows_beside(cards: tuple[CardView, ...], places: tuple[PlaceView, ...], stores: tuple[StoreView, ...], folk: tuple[PersonView, ...],
                opened: OpenView | None) -> set[tuple[LinkTo, str]]:
    """What a changeable answer's row can stand on (SC85). The stores are those that the page lists (SC46)."""
    there = set(on_screen(cards, (), places, ()).there) | {(LinkTo.PERSON, p.person) for p in folk}
    if opened is None or PagePart.LEDGER in opened.parts:
        there |= {(LinkTo.STORE, s.store) for s in stores
                  if s.rated and not s.camp and (not s.find or s.now is not None and s.now.start_value > 0)}
    return there


def on_screen(cards: tuple[CardView, ...], asked: tuple[QuestionView, ...], places: tuple[PlaceView, ...], screens: tuple[ScreenView, ...]) -> OnScreen:
    """A card is on the work page, or at the place it stands at."""
    pages = {p.place for p in places}
    there: set[tuple[LinkTo, str]] = {(LinkTo.PLACE, p) for p in pages}
    there |= {(LinkTo.QUESTION, q.question) for q in asked}
    there |= {(LinkTo.CARD, c.card) for c in cards if c.group is not None or c.place in pages}
    there |= {(LinkTo.TAB, s.screen.value) for s in screens}
    return OnScreen(there)
