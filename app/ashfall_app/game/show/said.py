"""What is being said: the scene, coming home, results, talk and notes. What plays after an unread scene waits for its end."""
from collections.abc import Iterable
from fractions import Fraction
from itertools import groupby

from ...design.conditions import Facts
from ...design.ids import PLAYER, PersonId
from ...design.records import HOME_SEQ, HomePart
from ...design.sides import point
from ...story.reading import Working
from ...story.state import Said
from ..told import BookPart, EndedView, HomeSpoken, HurtView, NoteView, PageView, PartView, SceneView, Spoken, TapOn, Voice
from .desk import Desk

VOICES = {"telling": Voice.TELLING, "journal": Voice.JOURNAL}
PARTS: dict[Fraction, HomePart] = {seq: part for part, seq in HOME_SEQ.items()}


def called(d: Desk, person: str, facts: Facts) -> str:
    """The sheets' `name` while one holds, the latest stretch's first. Nobody else's id is a word to hide (sheet_page.py says so too)."""
    if person == PLAYER:
        return d.words.own.get("person:player", "")
    return next((str(s.fields["name"]) for s in d.words.people.get(person, ()) if facts.holds(s.when)), person.capitalize())


def spoken(d: Desk, said: Said, facts: Facts) -> Spoken:
    line = d.words.lines.get(said.line)
    who = line.who if line is not None else "telling"
    voice = VOICES.get(who, Voice.PERSON)
    person = PersonId(who) if voice is Voice.PERSON else None
    tap = line.tap if line is not None else None
    spot = next((s for s in d.catalogue.screens if s.kind == "spots" and s.id == tap.spot), None) if tap is not None and tap.spot else None
    at = spot.fields.get("at") if spot is not None else None
    on = TapOn(tap.name, *point(at)) if tap is not None and tap.name and at is not None else None
    return Spoken(said.line, said.text, voice, person, called(d, who, facts) if person else None, None,
                  line is not None and line.struck, on, ())


def all_spoken(d: Desk, said: Iterable[Said]) -> tuple[Spoken, ...]:
    return tuple(spoken(d, s, d.facts) for s in said)


def scene(d: Desk) -> SceneView | None:
    """A name changes at the line that gives it, so each line is read with what those before it set."""
    playing = next((s for s in d.real.story.unshown if s.lines), None)
    if playing is None:
        return None
    work: Working = d.work.copy()
    out = list[Spoken]()
    for said in playing.lines:
        line = d.words.lines.get(said.line)
        if line is not None and line.sets:
            work.put(line.sets)
        out.append(spoken(d, said, work.facts))
    return SceneView(playing.beat, tuple(out), None, tuple(sorted(playing.moved.items())))


def home(d: Desk) -> tuple[HomeSpoken, ...]:
    out = list[HomeSpoken]()
    for said in d.real.page.last.coming_home:
        line = d.words.lines.get(said.line)
        part = PARTS.get(line.seq) if line is not None else None
        if part is not None:
            out.append(HomeSpoken(**vars(spoken(d, said, d.facts)), home_part=part))
    return tuple(out)


def ended(d: Desk) -> tuple[EndedView, ...]:
    """One whose scene is still unread is told after it (EN22)."""
    unread = {s.beat for s in d.real.story.unshown}
    return tuple(EndedView(e.result.finish.card, e.result.finish.outcome, all_spoken(d, e.result.lines),
                           tuple(HurtView(h.person, h.bed_until, h.work_until) for h in e.hurts))
                 for e in d.real.page.last.ended if e.result.after not in unread and e.result.finish.card in d.catalogue.cards)


def talk(d: Desk) -> tuple[Spoken, ...]:
    return () if d.held else all_spoken(d, d.real.page.last.talk)


def notes(d: Desk) -> tuple[NoteView, ...]:
    """Today's may have come with the scene that is unread."""
    today = d.real.calendar.days
    return tuple(NoteView(n.said.line, n.said.text, None, ()) for n in d.real.page.notes
                 if not n.dismissed and not (d.held and n.said.dawn >= today))


def journal(d: Desk) -> tuple[PartView, ...]:
    """The Book's journal, a page for each day something was written, in the words it was written with (EN80)."""
    pages = list[PageView]()
    today = d.real.calendar.days
    written_by = (said for said in d.real.story.journal if not (d.held and said.dawn >= today))
    for dawn, written in groupby(written_by, key=lambda said: said.dawn):
        lines = all_spoken(d, written)
        new = any(line.line not in d.real.page.looked.read for line in lines)
        title = f"{d.words.own.get('day', '')} {dawn}".strip()
        pages.append(PageView(f"journal_{dawn}", title, new, lines, None, None, ()))
    return (PartView(BookPart.JOURNAL, d.words.own.get("journal", ""), tuple(pages)),) if pages else ()
