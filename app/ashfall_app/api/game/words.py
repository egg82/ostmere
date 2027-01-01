"""Scenes, talk, notes, results and the Book: words that have been said or are being said."""
from ...game.views.book import BookPart, PageMark
from ...game.told import HomePart, LinkTo, Voice
from .base import Amount, At, Id, SceneId, Thing, Wire, Words
from .picture import Picture


class Link(Wire):
    """A page that something on screen names."""

    to: LinkTo
    id: Id
    words: Words
    """The part of the text that is tapped, as it stands there."""


class TapOn(Wire):
    """What a line waits for: marked in the picture at x, y (pixels), with a button that has its name."""

    name: Words
    x: int
    y: int


class Beside(Wire):
    to: LinkTo
    id: Id


class Line(Wire):
    """One line. A tap shows the next; nothing goes by itself."""

    line: Id
    text: Words
    voice: Voice
    person: Id | None
    """The speaker, for `person` alone."""
    name: Words | None
    """What the speaker is called as this is said. It can change within a scene."""
    face: Id | None
    struck: bool
    """Drawn struck through, and a screen reader is told so."""
    tap: TapOn | None
    """Null: any tap goes on. "Show the rest" stops here otherwise."""
    links: list[Link]
    leads: Beside | None
    """Where a tap on it goes (SC2), of what is waiting of the coming home and of a note's copy in the Book. Null: nowhere, and
    of every other line."""


class Cause(Wire):
    to: LinkTo
    """`card`, or `question` for an answer to it."""
    id: Id
    words: Words
    """The card's name or the answer's button, as the line was said."""


class DayLine(Line):
    """A line of the chronicle."""

    brought_by: Cause | None
    """What brought it. Null: no card or answer did, or it is from before that was kept."""


class TalkLine(Line):
    """A line of this visit's talk."""

    unheard: bool
    """The page hasn't said it has shown it."""
    reply: bool
    """What an answer brought, or a question that was left: said at once and always. If not, it is a nag or chatter."""


class HomeLine(Line):
    """A line of the coming-home scene."""

    home_part: HomePart
    """Which part of it the line is, for the heading over the part."""


class Scene(Wire):
    """The scene being played, whole. Report it with scene_shown once its last line has shown; the next one, if there is one,
    comes in that answer."""

    scene_id: SceneId
    lines: list[Line]
    picture: Picture | None
    """Null: there is no drawing of it."""
    moved: list[Amount]
    """What it put in the stores or took out, shown at its end."""
    at: At | None
    """When it happened. Every job in View.ended ended before it or at that instant, and is told first. Null: not known."""
    more: bool
    """Another scene, or words of a job that ended after it, come in the answer to its end."""


class End(Wire):
    """A screen of its own: at the end of the last open stretch, and the close's."""

    lines: list[Line]
    button: Words
    title: Words | None
    edge: Id | None
    """Sent back in LookRequest.end_ids as the player goes on."""


class Hurt(Wire):
    person: Id
    name: Words
    bed_until: At
    work_until: At
    """When they can work a full day again."""


class Ended(Wire):
    """News, in the order it happened: a job that has just ended, or the raids since the last look, which have lines and nothing else."""

    card: Id | None
    """Null: raids."""
    name: Words | None
    """The card's. Null: raids."""
    result: Thing | None
    """Null for a job with one way to end, or where the sheets have no words for how it did."""
    lines: list[Line]
    hurts: list[Hurt]
    replaced: bool
    """No longer at the top of the work page: a scene's line or a later job's words have its place. Its card still tells it."""
    at: At
    """When it ended. With the card, which end this is."""
    brought: list[Amount]
    """What the trip put in the stores, said under its words. Empty: nothing, or a job that is no trip."""
    unheard: bool
    """In the opening: the page hasn't said it has shown the words (LookRequest.talk_ids)."""
    left_undone: bool
    """The job has stages still to do, so it isn't finished."""


class Note(Wire):
    """Stays until it is dismissed (LookRequest). Its words are on a page of the Book from when it is first sent, where they are
    read again once it is dismissed (SC53): a dismissal brings no new view, so the page doesn't ask for the Book again."""

    line: Id
    text: Words
    beside: Beside | None
    """What it is about, if that is on screen."""
    links: list[Link]
    leads: Beside | None
    """Where a tap on it goes (SC2). Null: nowhere."""


class BookMarks(Wire):
    """What the page holds of the Book without its words, which are a request of their own (BookShown)."""

    revision: Id
    """Changes when anything in the Book's own words does, and not when a page is only read. Ask for the Book again when it differs."""
    new_page_ids: list[Id]
    """The pages not yet read, in the Book's order: part by part, each oldest first. The first is where the tab's mark leads.
    A page is read by naming it in LookRequest.page_ids."""
    person_ids: list[Id]
    """Whose pages the Book holds (SC52). A tapped person in a picture links to theirs (SC60)."""


class Decided(Wire):
    """A question of a person's that has an answer."""

    question: Id
    row_line: Words
    """The question in one line, for the closed row (SC20)."""
    paragraphs: list[Words]
    """What its card says besides its buttons, the last of which says what is asked; or what answering told, where it says nothing else."""
    button: Words
    """The button of the answer that stands."""
    change: bool
    """It can be changed for now, and is among the view's changeable ones."""


class BookPage(Wire):
    page: Id
    title: Words
    lines: list[Line]
    person: Id | None
    """Whose page it is."""
    sketch: Id | None
    """A piece's drawing. Null: the page is finished without one."""
    gone: list[Words]
    """Sentences saying what has gone from the page."""
    decided: list[Decided]
    """What the person asked and was given an answer to."""
    day_ids: list[Id]
    """The chronicle's pages of the days the person spoke, oldest first."""
    day_number: int | None
    """The day of a page of `happened`, by which the page names it without its lines. Null: a page of another part."""
    stains: list[PageMark]
    """The stains on a journal page, two at most; none on a page of another part."""


class Chapter(Wire):
    """One part of the Book that has opened."""

    part: BookPart
    title: Words
    pages: list[BookPage]
    """Oldest first. Empty for `waiting`, whose rows are the open questions."""
