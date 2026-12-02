"""The check on one-time pools (StoreEntry.one_time): a store nothing refills, so a card drawing it can leave the card
panel once it is empty. Raises ValueError naming the entry (refs.fail)."""
from typing import TYPE_CHECKING

from ...makers import card_makers, standing_makers
from ...refs import fail, outcomes

if TYPE_CHECKING:
    from ...schema import Opening


def check_one_time(o: "Opening") -> None:
    """No card or standing action makes a one-time store, and exactly one fill lands in it: its start amount or one
    outcome's stores."""
    for s in o.stores:
        if not s.one_time:
            continue
        if card_makers(o, s.id) or standing_makers(o, s.id):
            fail(f"store {s.id}", "is one_time but a card or standing action makes it")
        fills = (s.initial_items > 0) + sum(any(a.store == s.id for a in out.stores) for _, out in outcomes(o))
        if fills != 1:
            fail(f"store {s.id}", f"is one_time but {fills} fills land in it, not one")
