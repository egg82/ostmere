"""A card names everything it makes and takes from the moment it is on screen, whether the town has had it or not (SC80). Over
the real catalogue: only the Stores page and the head's tiles wait until there has been some."""
from dataclasses import replace


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.work import Named
from ashfall_app.game.show import cards
from ashfall_app.game.show.desk import desk
from ashfall_app.game.views.choices import CardView
from tests.game.past_opening import past_opening
from tests.game.shown.hands.test_crew_waits import town
from tests.game.shown.leaks import leaks, may
from tests.game.shown.random_saves import random_save
from tests.story import small
from tests.story.conftest import made

__all__ = ["made", "town"]


def named(card: CardView) -> set[StoreId]:
    hours = [h for h in (card.hour, card.round_hour) if h]
    return {*(s for s, _, _ in card.inputs), *card.gives, *(s for s, _ in card.makes),
            *(s for h in hours for s, _, _ in h.takes), *(s for h in hours for s, _ in h.makes)}


def bare(save: Save) -> Save:
    return replace(save, economy=replace(save.economy, stores={}))


def test_a_count_that_is_no_store_is_never_named(made: Catalogue) -> None:
    """A store with room for one that nothing spends only says that something has happened, such as that a crew has worked."""
    later = past_opening(small.new(made), made)
    every = frozenset(s.id for s in made.stretches)
    now = desk(replace(later, story=replace(later.story, opened=every)), made, Seam())
    counts = made.shown_stores - made.named_stores
    assert counts == {"n1_worked"}
    of = [c for c in made.cards.values() if c.standing and counts & {s for s, _ in c.standing.makes}]
    assert of, "no card's record puts anything in a count"
    assert {s for card in of for s in named(cards.card_view(now, card, None, False)) & counts} == set()


def test_a_store_that_was_never_had_and_that_no_card_on_screen_names_is_still_a_leak(made: Catalogue) -> None:
    save = bare(random_save(made, 2, False))
    got, ok = view(save, made), may(save, made)
    named_only = ok.named - ok.stores
    stray = min(made.named_stores - ok.stores - ok.named)
    assert named_only, "the save shows nothing that was never had"
    assert leaks(got, save, made) == []
    planted = replace(got, names={**got.names, (Named.STORE, stray): "planted", (Named.STORE, min(named_only)): "planted"})
    assert [out for out in leaks(planted, save, made) if out.startswith("name store")] == [f"name store {stray}"]
