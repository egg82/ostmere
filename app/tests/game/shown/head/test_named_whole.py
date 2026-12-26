"""A card names everything it makes and takes from the moment it is on screen, whether the town has had it or not (SC80). Over
the real catalogue: only the Stores page and the head's tiles wait until there has been some."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from ashfall_app.game.work import Named
from ashfall_app.game.show import cards, kept
from ashfall_app.game.show.desk import Desk, desk
from ashfall_app.game.views.choices import CardView
from tests.game.past_opening import past_opening
from tests.game.shown.hands.test_crew_waits import LINES, short_on, town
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


def rows(at: Desk, of: list[Card]) -> dict[CardId, set[StoreId]]:
    return {card.id: named(cards.card_view(at, card, None, False)) for card in of}


PARTS = 4


@pytest.mark.parametrize("part", range(PARTS))
def test_a_cards_row_is_the_same_whatever_the_stores_page_has(made: Catalogue, part: int) -> None:
    new = small.new(made)
    later, off = past_opening(new, made), dict[CardId, set[StoreId]]()
    for n, stretch in list(enumerate(made.stretches))[part::PARTS]:
        here = frozenset(s.id for s in made.stretches[:n + 1])
        save = bare(new if n == 0 else replace(later, story=replace(later.story, opened=here)))
        now = desk(save, made, Seam())
        every = replace(now)
        every.__dict__["stores"] = tuple(sorted(made.shown_stores))
        of = [c for c in made.cards.values() if c.stretch == stretch.id]
        had, all_of_it = rows(now, of), rows(every, of)
        off |= {card: all_of_it[card] - had[card] for card in had if all_of_it[card] != had[card]}
    assert off == {}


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


def test_a_need_line_names_a_store_whether_it_was_ever_held_or_not(made: Catalogue) -> None:
    later = past_opening(small.new(made), made)
    every = frozenset(s.id for s in made.stretches)
    now = desk(bare(replace(later, story=replace(later.story, opened=every))), made, Seam())
    had = replace(now)
    had.__dict__["stores"] = tuple(sorted(made.named_stores))
    parts = [part for c in made.cards.values() for needs in c.needs.values() for part in kept.need_parts(needs) if not now.facts.holds(part)]
    said = [(kept.need_line(now, part), kept.need_line(had, part)) for part in parts]
    assert any(all_of_it and all_of_it.words for _, all_of_it in said), "no card waits for a store"
    assert [all_of_it for none_of_it, all_of_it in said if none_of_it != all_of_it] == []


@pytest.mark.parametrize("seed", [2, 4, 9])
def test_every_store_a_card_names_has_its_word(made: Catalogue, seed: int) -> None:
    got: View = view(bare(random_save(made, seed, False)), made)
    stores = set[str]().union(*(named(c) for c in got.cards))
    assert stores - {s.store for s in got.stores}, "the save shows nothing that was never had"
    assert stores <= {i for kind, i in dict(got.names) if kind.value == "store"}
    assert wire_view(got).cards


def test_a_store_that_was_never_had_and_that_no_card_on_screen_names_is_still_a_leak(made: Catalogue) -> None:
    save = bare(random_save(made, 2, False))
    got, ok = view(save, made), may(save, made)
    named_only = ok.named - ok.stores
    stray = min(made.named_stores - ok.stores - ok.named)
    assert named_only, "the save shows nothing that was never had"
    assert leaks(got, save, made) == []
    planted = replace(got, names={**got.names, (Named.STORE, stray): "planted", (Named.STORE, min(named_only)): "planted"})
    assert [out for out in leaks(planted, save, made) if out.startswith("name store")] == [f"name store {stray}"]


@pytest.mark.parametrize("card", list(LINES))
def test_a_dry_line_names_a_store_that_was_never_had(town: tuple[Save, Catalogue], card: str) -> None:
    save, made = town
    store = StoreId(LINES[card][1])
    never = {s: there for s, there in save.economy.stores.items() if s != store}
    assert store in short_on(replace(save, economy=replace(save.economy, stores=never)), made, card)
