"""What is being said: the scene, coming home, results, talk and notes. What plays after an unread scene waits for its end."""
from collections.abc import Iterable
from fractions import Fraction

from ...design.conditions import Facts
from ...design.ids import PLAYER, PersonId
from ...design.records import HOME_SEQ, HomePart
from ...design.sides import point
from ...economy.stages import unlisted
from ...story.lines import called as story_called
from ...story.reading import Working
from ...story.state import Said
from ..told import EndedView, HomeSpoken, HurtView, NoteView, SceneView, Spoken, TapOn, Voice
from ..town.figures import face_of
from .backdrop import backdrop
from .before import kept_back
from .desk import Desk

VOICES = {"telling": Voice.TELLING, "journal": Voice.JOURNAL}
PARTS: dict[Fraction, HomePart] = {seq: part for part, seq in HOME_SEQ.items()}


def called(d: Desk, person: str, facts: Facts) -> str:
    if person == PLAYER:
        return d.words.own.get("person:player", "")
    return story_called(d.words.people.get(person, ()), person, facts)


def spoken(d: Desk, said: Said, facts: Facts) -> Spoken:
    line = d.words.lines.get(said.line)
    who = line.who if line is not None else "telling"
    voice = VOICES.get(who, Voice.PERSON)
    person = PersonId(who) if voice is Voice.PERSON else None
    tap = line.tap if line is not None else None
    spot = next((s for s in d.catalogue.screens if s.kind == "spots" and s.id == tap.spot), None) if tap is not None and tap.spot else None
    at = spot.fields.get("at") if spot is not None else None
    on = TapOn(tap.name, *point(at)) if tap is not None and tap.name and at is not None else None
    return Spoken(said.line, said.text, voice, person, called(d, who, facts) if person else None,
                  face_of(person, d.words.looks.get(person, ()), d.words.drawn, facts) if person else None,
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
    moved = tuple(sorted((s, by) for s, by in playing.moved.items() if s in d.catalogue.shown_stores))
    return SceneView(playing.beat, tuple(out), backdrop(d, playing), moved)


def home(d: Desk) -> tuple[HomeSpoken, ...]:
    out = list[HomeSpoken]()
    for said in d.real.page.last.coming_home:
        line = d.words.lines.get(said.line)
        part = PARTS.get(line.seq) if line is not None else None
        if part is not None:
            out.append(HomeSpoken(**vars(spoken(d, said, d.facts)), home_part=part))
    return tuple(out)


def ended(d: Desk) -> tuple[EndedView, ...]:
    """One whose scene is still unread is told after it (EN22). A card the page never lists is here for its words alone."""
    unread = {s.beat for s in d.real.story.unshown}
    return tuple(EndedView(e.result.finish.card, e.result.finish.outcome, all_spoken(d, e.result.lines),
                           tuple(HurtView(h.person, h.bed_until, h.work_until) for h in e.hurts), e.replaced)
                 for e in d.real.page.last.ended if e.result.after not in unread and (card := d.catalogue.cards.get(e.result.finish.card))
                 and (e.result.lines or not unlisted(card)))


def top_line(d: Desk) -> Spoken | None:
    line = d.real.page.top_line
    return None if line is None else spoken(d, line, d.facts)


def talk(d: Desk) -> tuple[Spoken, ...]:
    return () if d.held else all_spoken(d, d.real.page.last.talk)


def notes(d: Desk) -> tuple[NoteView, ...]:
    return tuple(NoteView(n.said.line, n.said.text, None, ()) for n in d.real.page.notes
                 if not n.dismissed and not kept_back(d.real, n.said))
