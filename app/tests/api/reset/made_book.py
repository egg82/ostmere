"""The Book's payloads: what the view says of it (BookMarks), and its own words (BookShown). Made up, as made_parts.py is."""
from ashfall_app.api.game import answers as r, words as w
from ashfall_app.api.game.convert_words import revision
from ashfall_app.game.views.book import BookPart
from ashfall_app.game.told import LinkTo, Voice
from tests.api.reset.made_parts import LONG, MILL, PEOPLE, QUAY, line, link

TITLES = {BookPart.HAPPENED: "Chronicle", BookPart.JOURNAL: "Journal", BookPart.DONE: "Done", BookPart.PEOPLE: "People", BookPart.NOTES: "Notes", BookPart.WAITING: "Waiting on you",
          BookPart.LONG_WORK: "The town's long work"}
LINKED = "Orla Attercliffe walked down to The mill at Farthing Bottom with the last tin of red."


class Pages:
    """One Book and which of its pages nobody has read."""

    def __init__(self) -> None:
        self.parts: dict[BookPart, list[w.BookPage]] = {part: [] for part in TITLES}
        self.new: set[str] = set()

    def add(self, part: BookPart, page: str, title: str, *texts: str, new: bool = False, **over: object) -> None:
        voice = Voice.JOURNAL if part is BookPart.JOURNAL else Voice.TELLING
        said = [line(f"{page}_{i}", t, voice, links=[link(LinkTo.PERSON, PEOPLE[0]), link(LinkTo.PLACE, MILL)] if t == LINKED else None)
                for i, t in enumerate(texts)]
        self.parts[part].append(w.BookPage.model_validate(
            {"page": page, "title": title, "lines": said, "person": None, "sketch": None, "gone": [], "decided": [], "day_ids": [], "day_number": None, "stains": [], **over}))
        if new:
            self.new.add(page)

    def chapters(self) -> list[w.Chapter]:
        return [w.Chapter(part=part, title=title, pages=self.parts[part]) for part, title in TITLES.items()]


def marks(book: Pages) -> w.BookMarks:
    chapters = book.chapters()
    return w.BookMarks(revision=revision(chapters), new_page_ids=[g.page for c in chapters for g in c.pages if g.page in book.new],
                       person_ids=[g.person for c in chapters for g in c.pages if g.person is not None])


def all_read() -> w.BookMarks:
    book = few()
    book.new.clear()
    return marks(book)


def shown(book: Pages) -> r.BookShown:
    chapters = book.chapters()
    return r.BookShown(kind="book", revision=revision(chapters), chapters=chapters)


def person(book: Pages, i: int, *texts: str, new: bool = False, gone: list[str] | None = None, **over: object) -> None:
    t = PEOPLE[i]
    book.add(BookPart.PEOPLE, f"f_{t.id}", t.name, *texts, new=new, person=t.id, gone=gone or [], **over)


def few() -> Pages:
    """A visit that has brought two pages of the journal, two of people, two days of what happened and one of the long work."""
    book = Pages()
    book.add(BookPart.JOURNAL, "j1", "The first coat", "We opened the red and it had gone thick on top.", "It stirred out in the end.")
    book.add(BookPart.JOURNAL, "j2", "Rain all morning", "Nothing dried. We counted brushes instead.")
    book.add(BookPart.JOURNAL, "j3", "The green door", LINKED, "The door is still green.", new=True, sketch="sketch_door")
    book.add(BookPart.JOURNAL, "j4", "What the kettle said", LONG, "Nobody argued with that.", new=True)
    person(book, 0, "Paints doors. Won't use a small brush.", LINKED, "Has started keeping the lids.", new=True, day_ids=["said_0", "said_1"],
           decided=[w.Decided(question="q8", row_line="The small brush", paragraphs=["Orla wants the small brush gone."], button="Keep it", change=False)])
    person(book, 1, "Mends the ladder, and then mends it again.", new=True,
           gone=["Something you knew about Bertrand Attercliffe is gone from this page."])
    person(book, 2, "Keeps the biscuits.", "Says there are none.")
    person(book, 3, "Asks about the brush.")
    book.add(BookPart.HAPPENED, "said_0", "Day 2", day_number=2)
    book.add(BookPart.HAPPENED, "said_1", "Day 3", day_number=3)
    book.add(BookPart.DONE, "done_c1", "Paint the mill door")
    book.add(BookPart.NOTES, "notes_2", "Notes", "The second coat goes on when the first is dry.", "Tap a tin to open it.")
    book.add(BookPart.LONG_WORK, "long_work", "The town's long work", "Forty boards done. Nobody has counted what's left.")
    return book


def full() -> Pages:
    """The Book at its fullest: hundreds of pages, scores of them unread, long names and long pages."""
    book = Pages()
    for i in range(260):
        book.add(BookPart.JOURNAL, f"j{i}", f"Day {i + 1}" if i % 9 else f"Day {i + 1}, when the whole back shed had to be done over again",
                 LONG if i % 11 == 0 or i == 200 else "We painted a door.", "Then we washed the brushes.",
                 new=i >= 200, sketch="sketch_door" if i % 3 == 0 else None)
    for i in range(len(PEOPLE)):
        person(book, i, "Paints doors.", LINKED, new=i % 8 == 1,
               gone=["Something you knew about them is gone from this page."] if i == 9 else [])
    for i in range(90):
        book.add(BookPart.HAPPENED, f"said_{i}", f"Day {i + 2}", day_number=i + 2)
    book.add(BookPart.LONG_WORK, "long_work", "The town's long work", "One more board.", LONG, "Nobody has counted the nails.")
    return book


def told(said: w.Line, card: str | None = None, answer: str | None = None) -> w.DayLine:
    words = card or answer
    to = LinkTo.CARD if card else LinkTo.QUESTION
    return w.DayLine(**dict(said), brought_by=w.Cause(to=to, id="c1", words=words) if words else None)


def day() -> r.DayShown:
    """The newest day of `few`: told, and said by two people, one of them twice."""
    orla, other = PEOPLE[0], PEOPLE[1]
    said = [line("d1", "The cart came in before the paint did."),
            line("d2", "Nine tins. All of them green.", Voice.PERSON, orla),
            line("d3", "It brought nine tins to The quay, all of them green.", links=[link(LinkTo.PLACE, QUAY)]),
            line("d4", "Then we paint it green.", Voice.PERSON, other),
            line("d5", "All of it?", Voice.PERSON, orla)]
    return r.DayShown(kind="day", page_id="said_1", said=[told(said[0], card="Fetch the paint"), *(told(x) for x in said[1:4]), told(said[4], answer="Green, all of it")])


def visit() -> dict[str, object]:
    return {"book": marks(few())}


def full_view() -> dict[str, object]:
    return {"book": marks(full())}
