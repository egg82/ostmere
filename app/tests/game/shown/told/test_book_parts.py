"""The Book's parts (SC52): one row of them, each from when it has something in it, but the chronicle, which is there from the first."""
from dataclasses import replace

from ashfall_app.design.cards import Again
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.api import new_save, view, visit
from ashfall_app.game.page import Look, Note, looked
from ashfall_app.game.save import Save
from ashfall_app.game.told import BookPart, PartView
from ashfall_app.story.state import Said
from tests.saves.towns.conftest import GAME

WORDS = {"heading:happened": "Chronicle", "voice:journal": "Journal", "heading:done_cards": "Done", "heading:notes": "Notes",
         "heading:waiting": "Waiting on you", "heading:day_page": "Day {n}"}
MADE = replace(GAME, screens=(*GAME.screens, *(Screen("ui-words", i, ALWAYS, {"kind": "heading", "text": t}) for i, t in WORDS.items())))
OLD, NEW = Said(LineKey("n_old"), "Older.", 0), Said(LineKey("n_new"), "Newer.", 2)


def quiet() -> Save:
    """A town with nothing said, written, asked or finished."""
    return new_save(MADE, 1, 40_000)


def parts(save: Save, made: Catalogue = MADE) -> dict[BookPart, PartView]:
    return {p.part: p for p in view(save, made).book}


def noted(*notes: Note) -> Save:
    save = quiet()
    return replace(save, page=replace(save.page, notes=notes))


def test_a_book_with_nothing_in_it_has_the_chronicle_alone():
    assert list(parts(quiet())) == [BookPart.HAPPENED]


def test_the_notes_have_a_page_of_their_own_newest_first_and_leave_the_journal():
    book = parts(noted(Note(OLD, True), Note(NEW)))
    assert BookPart.JOURNAL not in book
    [page] = book[BookPart.NOTES].pages
    assert [x.text for x in page.lines] == ["Newer.", "Older."] and page.new


def test_the_notes_are_new_until_their_page_is_read_or_every_one_is_dismissed_and_again_with_the_next():
    [page] = parts(noted(Note(OLD)))[BookPart.NOTES].pages
    save = noted(Note(OLD))
    read = replace(save, page=looked(save.page, Look(read=frozenset({page.page}))))
    assert not parts(read)[BookPart.NOTES].pages[0].new
    assert not parts(noted(Note(OLD, True)))[BookPart.NOTES].pages[0].new
    more = replace(read, page=replace(read.page, notes=(*read.page.notes, Note(NEW))))
    assert parts(more)[BookPart.NOTES].pages[0].new


def test_the_journal_holds_what_was_written_and_opens_with_it():
    save = noted(Note(NEW))
    book = parts(replace(save, story=replace(save.story, journal=(OLD,))))
    assert list(book) == [BookPart.HAPPENED, BookPart.JOURNAL, BookPart.NOTES]
    assert [[x.text for x in p.lines] for p in book[BookPart.JOURNAL].pages] == [["Older."]]


def test_a_finished_card_is_listed_by_name_and_never_new_and_one_that_has_stages_left_is_not():
    save, stages = quiet(), MADE.cards[CardId("wall")].stages
    assert stages is not None and stages > 1

    def at(stage: int) -> Save:
        return replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("wall"): CardState(stage=stage)}))
    assert BookPart.DONE not in parts(at(stages - 1))
    assert [(p.title, p.new) for p in parts(at(stages))[BookPart.DONE].pages] == [("name_wall", False)]


def test_a_card_that_passes_by_itself_is_not_among_the_finished_unless_it_waits_for_a_tap():
    wall = MADE.cards[CardId("wall")]
    save = quiet()
    over = replace(save, economy=replace(save.economy, cards={**save.economy.cards, wall.id: CardState(stage=wall.stages or 0)}))

    def listed(**as_: object) -> bool:
        return BookPart.DONE in parts(over, replace(MADE, cards={**MADE.cards, wall.id: replace(wall, **as_)}))
    assert not listed(passes=True, again=Again.NIGHT)
    assert listed(passes=True, again=Again.TAP) and listed(passes=False, again=Again.NIGHT)


def test_waiting_on_you_is_there_while_a_question_is():
    save = visit(quiet(), MADE, 60, True).save
    assert (BookPart.WAITING in parts(save)) == bool(view(save, MADE).questions)
