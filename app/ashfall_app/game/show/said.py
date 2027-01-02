"""What is being said: the scene, coming home, results, talk and notes. What plays after an unread scene waits for its end."""
from collections.abc import Iterable
from dataclasses import replace
from fractions import Fraction

from ...engine.core.ids import CardId, LineKey
from ...design.conditions import Fact, Facts
from ...design.evaluate import first, reads
from ...design.ids import PLAYER, PersonId
from ...design.records import HOME_SEQ, Beat, HomePart, OnStage
from ...design.scenes.landing import works_past
from ...design.scenes.waiting import left_out
from ...design.sides import point
from ...economy.cards import state_of
from ...economy.loads import brought
from ...economy.loop import Loop
from ...economy.stages import finished, unlisted
from ...story.lines import called as story_called
from ...story.reading import Working
from ...story.state import RaidTold, Said, Scene
from ...story.talk import ONCE_SHOWN
from ..drawn import Light, Picture
from ..town.telling import next_scene, told_later, waits
from ..told import Beside, EndedView, HomeSpoken, HurtView, SceneView, Spoken, TalkSpoken, TapOn, Voice
from ..town import drawn, town_light
from ..town.figures import face_of
from ..town.guests import Staged
from ..town.now import now_of, trips_away
from ..views.notes import NoteView
from .before import before, kept_back
from .leads import OnScreen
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


def backdrop(d: Desk, scene: Scene) -> Picture | None:
    """None: the sheets have no picture for its backdrop. Its words are those from before any unread scene, so that the picture
    gives no name ahead of the line that gives it. Whoever merely stands there and hasn't been met is left out, as a place's page leaves them out."""
    beat = d.catalogue.beats[scene.beat]
    unread = d.real.story.unread
    later = told_later(d.real.page, unread, scene)
    was, work = before(d.real, d.catalogue, d.seam, later)
    _, start = before(d.real, d.catalogue, d.seam, tuple(s for s in unread if s is scene or s in later))
    picture = first(beat.backdrop, start.facts.holds)
    if picture is None:
        return None
    now = now_of(d.catalogue, was.story, Loop(was.economy, d.catalogue, work.facts).now())
    lines = tuple(line for said in scene.lines if (line := d.words.lines.get(said.line)) is not None)
    out = left_out(beat, work.facts, lines, _out_on_a_job(d, beat, work.facts))
    who = tuple(person for person in beat.who if person not in out)
    there = drawn(d.catalogue, work.facts, picture, _light(d, beat, start.facts), replace(now, scene=who, asked=(), built=()),
                  told=d.facts, staged=Staged(who, beat.seats, (*beat.heard, *out), beat.stands))
    return there and replace(there, figures=tuple(f for f in there.figures if f.person in who or f.person in d.met))


def _out_on_a_job(d: Desk, beat: Beat, facts: Facts) -> frozenset[PersonId]:
    """Who had left the town as the scene happened. Not those on a job it is a part of, nor the party whose coming home it tells, some of
    whom may be out again on another: of the card it lands on, or of one whose `sent:` says whether it plays or who is in it."""
    cards, at = d.real.economy.cards, d.real.page.happened.get(beat.id)
    gone = {person for card, trip in trips_away(d.catalogue, d.real.economy).items()
            if (at is None or trip.left_at < at) and not works_past(d.catalogue, beat, d.catalogue.cards[card], facts)
            for person in (*trip.people, *trip.along)}
    told = {CardId(name) for when in (beat.when, *(when for _, when in beat.leaves_out)) for fact, name in reads(when) if fact is Fact.SENT}
    if isinstance(beat.lands, OnStage):
        told.add(beat.lands.card)
    trips = (trip for card in told if (state := cards.get(card)) for trip in (state.trip, state.last_trip) if trip)
    return frozenset(gone.difference(person for trip in trips for person in (*trip.people, *trip.along)))


def _light(d: Desk, beat: Beat, start: Facts) -> Light:
    """The beat's own, but a `day` in a stretch that lights the town itself is the town's light as the scene started, before
    what it sets itself (ruling 578)."""
    light = Light(beat.light)
    if light is not Light.DAY or not any(s.light for s in d.catalogue.stretches if s.id == beat.stretch):
        return light
    return town_light(d.catalogue, start, d.save.calendar, d.real.economy.time)


def scene(d: Desk) -> SceneView | None:
    playing = next_scene(d.real.page, d.real.story.unshown)
    if playing is None:
        return None
    moved = tuple(sorted((s, by) for s, by in playing.moved.items() if s in d.catalogue.shown_stores))
    return SceneView(playing.beat, scene_lines(d, playing), backdrop(d, playing), moved, d.real.page.happened.get(playing.beat), _more(d, playing))


def _more(d: Desk, playing: Scene) -> bool:
    page, unshown = d.real.page, d.real.story.unshown
    return any(s.lines for s in unshown if s is not playing) or any(
        s.text for e in page.last.ended if waits(page, e, unshown) for s in e.result.lines)


def scene_lines(d: Desk, playing: Scene) -> tuple[Spoken, ...]:
    """A name changes at the line that gives it, so each line is read with what those before it set."""
    work: Working = d.work.copy()
    out = list[Spoken]()
    for said in playing.lines:
        line = d.words.lines.get(said.line)
        if line is not None and line.sets:
            work.put(line.sets)
        out.append(spoken(d, said, work.facts))
    return tuple(out)


def home(d: Desk, on: OnScreen) -> tuple[HomeSpoken, ...]:
    out = list[HomeSpoken]()
    for said in d.real.page.last.coming_home:
        line = d.words.lines.get(said.line)
        part = PARTS.get(line.seq) if line is not None else None
        if part is not None:
            out.append(HomeSpoken(**vars(spoken(d, said, d.facts)), home_part=part, leads=on.led(line.leads) if line else None))
    return tuple(out)


def ended(d: Desk) -> tuple[EndedView, ...]:
    """One that ended after a scene nobody has read is told after it (EN22). A card the page never lists is here for its words alone."""
    owed, out = set(d.real.page.unheard), list[EndedView]()
    given = set[tuple[CardId, int]]()   # what a trip brought is said once, under the newest words of its end
    for e in reversed(d.real.page.last.ended):   # an outcome's line is said each time, and is the newest one's to show
        if waits(d.real.page, e, d.real.story.unshown):
            continue
        lines = {s.line for s in e.result.lines}
        if isinstance(e.result, RaidTold):
            out.append(EndedView(None, None, all_spoken(d, e.result.lines), (), e.replaced, e.at, bool(owed & lines)))
            owed -= lines
            continue
        card = d.catalogue.cards.get(e.result.finish.card)
        if not card or not (e.result.lines or not unlisted(card)):
            continue
        finish = (e.result.finish.card, e.result.finish.at)
        got = () if finish in given else tuple(x for x in brought.of(d.save.economy.tallies, *finish) if x[0] in d.catalogue.shown_stores)
        given.add(finish)
        out.append(EndedView(e.result.finish.card, e.result.finish.outcome, all_spoken(d, e.result.lines),
                             tuple(HurtView(h.person, h.bed_until, h.work_until) for h in e.hurts), e.replaced,
                             e.at, bool(owed & lines), card.stages is not None and not finished(state_of(d.save.economy, card.id), card), got))
        owed -= lines
    return tuple(reversed(out))


def stood(d: Desk) -> tuple[Spoken, ...]:
    return all_spoken(d, d.real.page.stood)


def top_line(d: Desk) -> Spoken | None:
    line = d.real.page.top_line
    return None if line is None else spoken(d, line, d.facts)


def talk(d: Desk) -> tuple[TalkSpoken, ...]:
    owed = d.real.page.unheard | d.real.page.unseen
    return () if d.held else tuple(TalkSpoken(**vars(spoken(d, s, d.facts)), unheard=s.line in owed, reply=not _daily(d, s)) for s in d.real.page.last.talk)


def _daily(d: Desk, said: Said) -> bool:
    line = d.words.lines.get(said.line)
    return line is not None and line.where in ONCE_SHOWN


def notes(d: Desk, on: OnScreen) -> tuple[NoteView, ...]:
    return tuple(NoteView(n.said.line, n.said.text, d.words.beside.get(n.said.line), (), note_leads(d, n.said.line, on)) for n in d.real.page.notes
                 if not n.dismissed and not kept_back(d.real, n.said))


def note_leads(d: Desk, line: LineKey, on: OnScreen) -> Beside | None:
    """A record's own `leads`, else what it stands beside, whose page the browser looks for."""
    return on.led(d.words.note_leads[line]) if line in d.words.note_leads else d.words.beside.get(line)
