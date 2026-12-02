"""The checks on one-time pools (StoreEntry.one_time): a store nothing refills, so a card drawing it can leave the card
panel once it is empty. Raises ValueError naming the entry (refs.fail)."""
from typing import TYPE_CHECKING

from ...makers import card_makers, card_takes, makers_by_store, standing_makers
from ...refs import fail, outcomes

if TYPE_CHECKING:
    from ...schema import Opening


def check_one_time_stated(o: "Opening") -> None:
    """A store some card takes and no card makes says `one_time` either way: a new pool cannot skip the decision."""
    made = makers_by_store(o)
    taken = {st for c in o.cards for st in card_takes(c)}
    for s in o.stores:
        if s.id in taken and s.id not in made and s.one_time is None:
            fail(f"store {s.id}", "is taken by a card and made by none, so it must state one_time = true or false")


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
