"""Who a card's trip keeps."""
from ...design.catalogue import Catalogue
from ...design.ids import PersonId
from ..state import CardState


def on_it(catalogue: Catalogue, state: CardState) -> tuple[PersonId, ...]:
    """Everybody a card's trip keeps: those picked, those along, and whoever one of its settings names."""
    if state.trip is None:
        return ()
    named = (PersonId(str(v)) for v in state.trip.settings.values() if isinstance(v, str) and v in catalogue.people)
    return tuple(dict.fromkeys((*state.trip.people, *state.trip.along, *named)))
