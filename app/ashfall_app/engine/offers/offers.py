"""Offers: someone asks the player something, with two or more answers. Type Objects only; their state is three
only-growing unlocks (shown, answered, which answer). Semantics: design/people/townsfolk.txt, "Offers"."""
from dataclasses import dataclass

from ..cards.cards import Outcome
from ..core.ids import AnswerId, CardId, KindId, OfferId, RoleId


@dataclass(frozen=True)
class AnswerDef:
    """One answer: what lands when it is given, as a trigger's outcome lands."""

    id: AnswerId
    outcome: Outcome = Outcome()
    role: RoleId | None = None
    """What this answer means in its offer's kind (design/offers/offer-kinds.txt, "OFFER KINDS"); set exactly when the offer has a kind."""


@dataclass(frozen=True)
class OfferDef:
    """An offer and its answers, in the order the page shows them (two or more; answer ids unique across offers).
    What shows it is an ordinary trigger whose outcome unlocks it (the loader makes one per offer)."""

    id: OfferId
    answers: tuple[AnswerDef, ...]
    kind: KindId | None = None
    """The group of offers this one belongs to; every offer of a kind has the same roles."""
    holds: tuple[CardId, ...] = ()
    """The work a dilemma holds while it is open (shown, not answered): none of these cards' work moves and a tap of
    one is not ready until the offer is answered (design/offers/dilemma-holds.txt, "DILEMMA HOLDS")."""
