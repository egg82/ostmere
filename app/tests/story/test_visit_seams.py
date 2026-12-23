"""What a visit tells the economy besides a scene's own moves (EN51, EN68, EN84)."""
from dataclasses import dataclass, replace

from ashfall_app.design.conditions import Atom, Fact, Facts
from ashfall_app.design.ids import PlaceId, StretchId
from ashfall_app.economy.arcana import COUNTS_FROM, gained
from ashfall_app.economy.steps import CardsShown, RaidsTold
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.save import Save
from tests.story.small import TWO_ID, World, beat, card, catalogue, look, new, owe, seen, sit


@dataclass
class Town(World):
    level: int = 0

    def arcana(self) -> int:
        return self.level

    def on_screen(self, facts: Facts) -> tuple[CardId, ...]:
        return (CardId("next"),) if facts.holds(Atom(Fact.SEEN, "a")) else ()


def raided(save: Save) -> Save:
    raids = replace(save.economy.raids, untold=((PlaceId("road"), StoreId("wood"), 3),))
    return replace(save, economy=replace(save.economy, raids=raids))


def test_a_visit_says_at_its_end_which_raids_were_told_and_which_cards_are_up() -> None:
    book, town = catalogue((beat("a"),)), Town()
    look(raided(new(book)), book, 1, town)
    assert town.applied == [RaidsTold(), CardsShown((CardId("next"),))]


def test_a_visit_with_nothing_to_tell_asks_nothing() -> None:
    book, town = catalogue((beat("b"),)), Town()
    look(new(book), book, 1, town)
    assert town.applied == []


def test_a_raid_while_the_page_is_open_waits_to_be_told() -> None:
    book, town = catalogue((beat("a"), beat("b", stage=("hut", 1))), cards=(card("hut"),)), Town({"hut": 1})
    save = look(new(book), book, 1, World()).save
    sit(raided(owe(save, "hut")), book, town)
    assert town.applied == [CardsShown((CardId("next"),))]


def test_en84_the_level_is_kept_as_the_stretch_opens_and_never_again() -> None:
    book = catalogue((beat("a"),), second_opens=seen("a"))
    book = replace(book, stretches=tuple(replace(s, id=COUNTS_FROM) if s.id == TWO_ID else s for s in book.stretches))
    before = new(book)
    assert (before.economy.arcana_from, StretchId("iv-1") in before.story.opened) == (None, False)
    opened = look(before, book, 1, Town(level=4)).save
    later = look(opened, book, 1, Town(level=6)).save
    assert (opened.economy.arcana_from, later.economy.arcana_from, gained(later.economy, 6)) == (4, 4, 2)
    old = replace(later, economy=replace(later.economy, arcana_from=None))
    assert look(old, book, 0, Town(level=6)).save.economy.arcana_from == 6
