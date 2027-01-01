"""Scenes, talk, notes, results and the Book, from the view to the wire."""
from collections.abc import Iterable
from hashlib import sha256

from ...game import told
from ...game.views.book import PartView
from ...game.views.notes import NoteSpoken, NoteView
from ...game.work import Named
from . import words
from .convert_drawn import picture
from .names import Names


def beside(b: told.Beside | None) -> words.Beside | None:
    return None if b is None else words.Beside(to=b.to, id=b.id)


def link(k: told.Link) -> words.Link:
    return words.Link(to=k.to, id=k.id, words=k.words)


def line(s: told.Spoken) -> words.Line:
    return words.Line(
        line=s.line, text=s.text, voice=s.voice, person=s.person, name=s.name, face=s.face, struck=s.struck,
        tap=None if s.tap is None else words.TapOn(name=s.tap.name, x=s.tap.x, y=s.tap.y), links=[link(k) for k in s.links],
        leads=beside(s.leads) if isinstance(s, (told.HomeSpoken, NoteSpoken)) else None,
    )


def day_line(s: told.DaySpoken) -> words.DayLine:
    return words.DayLine(**dict(line(s)), brought_by=None if s.cause is None else words.Cause(to=s.cause.to, id=s.cause.id, words=s.cause.words))


def talk_line(s: told.TalkSpoken) -> words.TalkLine:
    return words.TalkLine(**dict(line(s)), unheard=s.unheard, reply=s.reply)


def home_line(s: told.HomeSpoken) -> words.HomeLine:
    return words.HomeLine(**dict(line(s)), home_part=s.home_part)


def scene(n: Names, s: told.SceneView) -> words.Scene:
    return words.Scene(scene_id=s.beat, lines=[line(x) for x in s.lines], picture=None if s.picture is None else picture(n, s.picture), moved=n.amounts(s.moved), at=s.at, more=s.more)


def end(e: told.EndView) -> words.End:
    return words.End(lines=[line(x) for x in e.lines], button=e.button, title=e.title, edge=e.edge)


def hurts(n: Names, rows: Iterable[told.HurtView]) -> list[words.Hurt]:
    return [words.Hurt(person=h.person, name=n(Named.PERSON, h.person), bed_until=h.bed_until, work_until=h.work_until) for h in rows]


def ended(n: Names, e: told.EndedView) -> words.Ended:
    return words.Ended(
        card=e.card, name=None if e.card is None else n(Named.CARD, e.card), result=None if e.outcome is None else n.maybe_thing(Named.OUTCOME, e.outcome),
        lines=[line(x) for x in e.lines], hurts=hurts(n, e.hurts), replaced=e.replaced, at=e.at, brought=n.amounts(e.brought),
        unheard=e.unheard,
        left_undone=e.left_undone,
    )


def note(x: NoteView) -> words.Note:
    return words.Note(line=x.line, text=x.text, beside=beside(x.beside), links=[link(k) for k in x.links], leads=beside(x.leads))


def chapter(p: PartView) -> words.Chapter:
    return words.Chapter(
        part=p.part, title=p.title,
        pages=[words.BookPage(page=g.page, title=g.title, lines=[line(x) for x in g.lines], person=g.person,
                              sketch=g.sketch, gone=list(g.gone), day_ids=list(g.days), day_number=g.day_number, stains=list(g.stains),
                              decided=[words.Decided(question=q.question, row_line=q.row_line, paragraphs=list(q.asked), button=q.answer, change=q.change) for q in g.decided]) for g in p.pages],
    )


def revision(parts: list[words.Chapter]) -> str:
    """The same words give the same one, on any server."""
    return sha256("".join(p.model_dump_json() for p in parts).encode()).hexdigest()[:16]


def book_marks(book: tuple[PartView, ...]) -> words.BookMarks:
    return words.BookMarks(revision=revision([chapter(p) for p in book]),
                           new_page_ids=[g.page for p in book for g in p.pages if g.new],
                           person_ids=[g.person for p in book for g in p.pages if g.person is not None])
