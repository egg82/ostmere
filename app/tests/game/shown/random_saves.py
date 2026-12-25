"""Saves of a catalogue at any point of its story, from a seed: not ones a play would reach, and none that need be."""
from collections.abc import Iterable
from dataclasses import replace
from random import Random

from ashfall_app.design.cards import Card, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.ids import OutcomeId, StateId
from ashfall_app.design.records import Beat, StateDef, StateKind
from ashfall_app.economy.state import CardShare, CardState, Mix, Trip
from ashfall_app.engine.core.ids import MixId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.calendar import Calendar
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.page import CardLook, Ended, LastVisit, Look, Note, Page
from ashfall_app.game.save import Save
from ashfall_app.game.visits import settled
from ashfall_app.story.state import Asked, Finish, Result, Said, Scene, Since
from tests.game.late_save import DAYS
from tests.game.past_opening import ENDS, past_opening
from tests.story import small


def random_save(made: Catalogue, seed: int, unread: bool) -> Save:
    roll = Random(seed)
    upto = roll.randint(1, len(made.stretches))
    here = {s.id for s in made.stretches[:upto]}
    save = past_opening(small.new(made), made) if upto > 1 else small.new(made)
    now = here - save.story.ended
    states = {s.id: value for s in made.states.values()
              if s.rule is None and not s.measured and s.stretch in now and s.id != ENDS and roll.random() < 0.6 and (value := _value(s, roll)) is not None}
    beats = [b for b in made.beats.values() if b.stretch in here]
    seen = {b.id: Since(roll.randint(0, DAYS), 1) for b in beats if roll.random() < 0.8}
    unmade = _set_by(b for b in beats if b.id not in seen) - _set_by(b for b in beats if b.id in seen)
    states = {name: value for name, value in states.items() if (name, value) not in unmade}   # as in play, where only a scene that played set it
    story = replace(save.story, states={**save.story.states, **states}, seen=seen, opened=frozenset(here))
    asked = {q.id: Asked(Since(DAYS, 1), seen=Since(DAYS, 1) if roll.random() < 0.5 else None)
             for q in made.questions.values() if q.stretch in here and roll.random() < 0.05}
    save = replace(save, calendar=Calendar(20_000, DAYS, DAYS), story=replace(story, asked=asked))
    cards = [c for c in made.cards.values() if c.stretch in now]
    people = tuple(made.people)[1:]
    trip = Trip(tuple(roll.sample(people, 2)), (), 0, 90, {})
    touched = {c.id: CardState(roll.randint(0, c.stages or 0), last_trip=trip) for c in cards if roll.random() < 0.5}
    stores = {s: Segment(0, roll.randint(0, 50) * QUANTITY_SCALE, 0) for s in sorted(made.stores) if roll.random() < 0.4}
    standing = [c.id for c in cards if c.standing]
    mixes = (Mix(MixId("mine"), "Mine", tuple(CardShare(c, 900) for c in roll.sample(standing, min(3, len(standing))))),)
    save = replace(save, economy=replace(save.economy, cards=touched, stores=stores, mixes=mixes), page=_page(made, roll, cards))
    if unread:
        facts = facts_of(settled(save, made, Seam()), made, Seam())
        scenes = [b for b in beats if facts.holds(b.when)   # it played, and with `was` empty its `when` holds as things are
                  and any(x.text for x in made.lines.get(str(b.id), ()))]
        beat = roll.choice(scenes)
        said = tuple(Said(x.id, x.text, DAYS) for x in made.lines[str(beat.id)] if x.text)[:5]
        gave = {s: QUANTITY_SCALE for s in roll.sample(sorted(made.stores), 2)}
        save = replace(save, story=replace(save.story, seen={beat.id: Since(DAYS, 1), **save.story.seen}, unshown=(Scene(beat.id, said, gave),)))   # a scene is seen as it plays
    return settled(save, made, Seam())


def _set_by(beats: Iterable[Beat]) -> set[tuple[StateId, Value]]:
    return {(name, to.value) for beat in beats for name, to in beat.sets.items() if isinstance(to, SetTo)}


def _page(made: Catalogue, roll: Random, cards: list[Card]) -> Page:
    looks = {c.id: CardLook(0, {}, False) for c in cards if roll.random() < 0.5}
    lines = [x for each in made.lines.values() for x in each if x.text]
    said = [Said(x.id, x.text, DAYS - n) for n, x in enumerate(roll.sample(lines, 4))]
    result = Result(Finish(roll.choice(cards).id, 1, OutcomeId("held"), 5), (said[0],))
    return Page(Look(cards=looks), (Note(said[1]), Note(said[2], True)), LastVisit((), (Ended(result, ()),), (said[3],)))


def _value(s: StateDef, roll: Random) -> Value:
    if s.kind is StateKind.COUNT:
        return roll.randint(0, 5)
    return roll.choice(s.values) if s.values else True

