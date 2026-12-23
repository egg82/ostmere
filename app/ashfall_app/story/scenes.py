"""Which scenes a visit plays, and what playing one does (EN15 to EN21)."""
from collections.abc import Callable
from dataclasses import dataclass, replace

from ..design.conditions import Fact
from ..design.effects import Effect
from ..design.ids import PLAYER, BeatId, PersonId, StateId
from ..design.records import Beat, Line, Move, OnStage
from ..design.scenes.landing import reached, works_past
from ..design.scenes.moves import Held, come_to
from ..engine.core.ids import CardId, StoreId
from .lines import fill, versions
from .reading import Working
from .state import Said, Scene

WAITING_SCENES = 3
"""The most waiting scenes one visit plays, besides those a card brought (EN15)."""

type Ask = Effect | Move | CardId
"""A cost or gift, a scene's gives and takes, or a finished card to reopen. An effect whose `each` is something the story does,
a scene or an answer, is asked for as it happens."""


def picks(work: Working, after_night: bool, just_back: bool) -> tuple[BeatId, ...]:
    """What this visit plays, in story order: every scene a card brought and the first few that were waiting, or just back from
    days away one of them all, a card's first. Scenes that were picked and never read to the end come before these and take up
    the room."""
    ready = [b for b in work.catalogue.beats.values() if not b.at_once and _can_play(b, work, after_night)]
    brought = [b.id for b in ready if isinstance(b.lands, OnStage)]
    waiting = [b.id for b in ready if not isinstance(b.lands, OnStage)][:max(0, WAITING_SCENES - _unread(work, waiting=True))]
    plays = [*brought, *waiting][:max(0, 1 - _unread(work)) if just_back else None]
    return tuple(b.id for b in ready if b.id in plays)


def brought_since(work: Working, last: int) -> tuple[BeatId, ...]:
    """The scenes of what finished after `last`, in story order."""
    done = {OnStage(f.card, f.stage) for f in work.story.owed if f.at > last}
    return tuple(b.id for b in work.catalogue.beats.values() if not b.at_once and b.lands in done and _can_play(b, work, False))


def at_once(work: Working, after_night: bool, played: tuple[BeatId, ...]) -> Beat | None:
    """The first `at_once` scene that can play now and hasn't in this visit (EN17)."""
    return next((b for b in work.catalogue.beats.values() if b.at_once and b.id not in played and _can_play(b, work, after_night)),
                None)


def kept_away(beat: Beat, work: Working) -> bool:
    """The town is hushed (EN12), or somebody the scene can't do without is out on a job (EN19)."""
    if not work.facts.holds(beat.hush):
        return True
    speakers = {PersonId(line.who) for line in _lines(beat, work)} & set(beat.who)
    needed = speakers | set(beat.waits_for) | ({PLAYER} & set(beat.who))
    jobs = {card for person in needed if (card := work.facts.busy(person)) is not None}
    return any(not works_past(work.catalogue, beat, work.catalogue.cards[card], work.facts) for card in jobs)


@dataclass(frozen=True)
class Played:
    work: Working
    scene: Scene
    asks: tuple[Ask, ...]


def play(before: Working, beat: Beat, store: Callable[[StoreId], Held]) -> Played:
    """Every version is picked, then what those lines and the scene set is applied, and only then are its gives, takes and
    `reopens` read. The words are filled from the save as the scene starts."""
    for clear in beat.clears:
        if before.facts.holds(clear.when):
            before.clear(clear)
    lines, first, work = _lines(beat, before), beat.id not in before.story.seen, before.copy()
    for sets in (*(line.sets for line in lines), beat.sets):
        work.put(sets)
    work.play(beat.id, first)
    work.undrop(beat.id)
    moves = tuple(m for m in beat.moves if work.facts.holds(m.when))
    moved = come_to(moves, store, lambda count: _count(work, count))
    reopened = tuple(card for when, card in beat.reopens if work.facts.holds(when))
    said = tuple(Said(line.id, fill(line, before.facts, moved, ()), before.now.dawn) for line in lines if line.text)
    scene = Scene(beat.id, said, moved, first)
    if said:
        work.change(replace(work.story, unshown=(*work.story.unshown, scene)))
    return Played(work, scene, (*moves, *reopened))


def _can_play(beat: Beat, work: Working, after_night: bool) -> bool:
    if beat.id in work.story.dropped or beat.id in work.story.seen and not beat.repeats:
        return False
    return _landed(beat, work, after_night) and work.facts.holds(beat.when) and not kept_away(beat, work)


def _landed(beat: Beat, work: Working, after_night: bool) -> bool:
    """A scene on a card's stage is pending from when the stage is done, and one that repeats plays once each time it is."""
    if not isinstance(beat.lands, OnStage):
        return after_night or not beat.lands.light
    if beat.repeats:
        return any((f.card, f.stage) == (beat.lands.card, beat.lands.stage) for f in work.story.owed)
    return reached(work.catalogue.cards[beat.lands.card], beat.lands.stage, work.facts)


def _lines(beat: Beat, work: Working) -> tuple[Line, ...]:
    """A scene that `says` a state has the lines of its value, and none when it has no value (EN18)."""
    where = beat.id if beat.says is None else work.facts.value((Fact.STATE, beat.says))
    return () if where is None else versions(work.catalogue, str(where), work.facts)


def _unread(work: Working, waiting: bool = False) -> int:
    """`waiting` leaves out those a card brought."""
    beats = (work.catalogue.beats[scene.beat] for scene in work.story.unshown if scene.beat in work.catalogue.beats)
    return sum(not b.at_once and not (waiting and isinstance(b.lands, OnStage)) for b in beats)


def _count(work: Working, name: StateId) -> int:
    return int(str(work.facts.value((Fact.STATE, name)) or 0))
