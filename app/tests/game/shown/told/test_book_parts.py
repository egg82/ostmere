"""The Book's parts (SC52): one row of them, each from when it has something in it, but the chronicle, which is there from the first."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert_words import chapter
from ashfall_app.design.cards import Again
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Line, Screen
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.api import new_save, view, visit
from ashfall_app.game.page import Note
from ashfall_app.game.save import Save
from ashfall_app.game.views.book import BookPart, PartView
from ashfall_app.game.told import Beside, LinkTo
from ashfall_app.story.state import Said
from tests.saves.towns.conftest import GAME
from tests.story.small import flag, line

WORDS = {"heading:happened": "Chronicle", "voice:journal": "Journal", "heading:done_cards": "Done", "heading:notes": "Notes",
         "heading:waiting": "Waiting on you", "heading:journal_pages": "Journal", "heading:waiting_part": "Waiting",
         "heading:day_page": "Day {n}", "heading:long_work": "The long work"}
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


def test_a_book_with_nothing_in_it_has_the_chronicle_and_the_journal():
    assert list(parts(quiet())) == [BookPart.HAPPENED, BookPart.JOURNAL]


def test_the_notes_have_a_page_of_their_own_newest_first_and_leave_the_journal():
    book = parts(noted(Note(OLD, True), Note(NEW)))
    assert book[BookPart.JOURNAL].pages == ()
    [page] = book[BookPart.NOTES].pages
    assert [x.text for x in page.lines] == ["Newer.", "Older."]


def test_the_notes_never_count_as_new_dismissed_or_not():
    for notes in ((Note(OLD),), (Note(OLD, True),), (Note(OLD, True), Note(NEW))):
        [page] = parts(noted(*notes))[BookPart.NOTES].pages
        assert not page.new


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


def worked(rows: dict[str, tuple[Line, ...]]) -> Catalogue:
    """With `rows` of the long work, each row's lines in the order the compile looks at them: the latest stretch's first."""
    said = {f"long_work:{row}": lines for row, lines in rows.items()}
    ids = {x.id for lines in rows.values() for x in lines}
    return replace(MADE, lines={**MADE.lines, **said}, line_ids=MADE.line_ids | ids)


def rows(made: Catalogue) -> list[str]:
    part = parts(quiet(), made).get(BookPart.LONG_WORK)
    return [] if part is None else [x.text for page in part.pages for x in page.lines]


def of(row: str, name: str, holds: bool = True) -> Line:
    return line(name, f"long_work:{row}", when=ALWAYS if holds else flag("never"))


def test_the_long_work_is_a_line_for_each_row_in_the_order_of_the_rows():
    made = worked({row: (of(row, row),) for row in ("north", "road", "dead", "record", "paper")})
    assert rows(made) == ["dead", "paper", "road", "record", "north"]


def test_a_row_is_the_first_of_its_lines_that_holds_and_falls_back_to_an_earlier_one():
    assert rows(worked({"road": (of("road", "latest"), of("road", "before"))})) == ["latest"]
    assert rows(worked({"road": (of("road", "latest", False), of("road", "before"))})) == ["before"]


def test_with_no_row_there_is_no_long_work_and_no_heading():
    book = parts(quiet(), worked({"road": (of("road", "latest", False),)}))
    assert BookPart.LONG_WORK not in book and BookPart.DONE not in book


def test_done_is_there_for_the_long_work_alone_which_is_never_new():
    book = parts(quiet(), worked({"road": (of("road", "latest"),)}))
    assert book[BookPart.DONE].pages == ()
    assert book[BookPart.LONG_WORK].title == "The long work"
    [page] = book[BookPart.LONG_WORK].pages
    assert not page.new


@pytest.mark.parametrize(("tab", "there"), [("work", Beside(LinkTo.TAB, "work")), ("no_such_tab", None)])
def test_a_notes_copy_leads_where_the_note_does_while_that_is_there(tab: str, there: Beside | None) -> None:
    record = Screen("screen", "older", ALWAYS, {"lines": (OLD.line,), "leads": {"tab": tab}})
    made = replace(MADE, screens=(*MADE.screens, record))
    sent = view(noted(Note(OLD)), made)
    [chapter_] = [chapter(p) for p in sent.book if p.part is BookPart.NOTES]
    [line_] = chapter_.pages[0].lines
    assert sent.notes[0].leads == there
    assert (line_.leads and (line_.leads.to, line_.leads.id)) == (there and (there.to, there.id))
