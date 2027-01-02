"""Which scenes a visit plays, and what playing one does (EN15 to EN21)."""
from collections.abc import Callable, Container, Iterable, Iterator, Mapping, Set
from dataclasses import dataclass, replace

from ..design.conditions import Fact, Facts
from ..design.effects import Effect
from ..design.ids import PLAYER, BeatId, PersonId, StateId
from ..design.records import Beat, Line, Move, OnInstant, OnStage, OnVisit
from ..design.scenes.landing import works_past
from ..design.scenes.moves import Held, come_to, of_the_whole
from ..design.parts.worked_out import counted
from ..engine.core.ids import CardId, StoreId
from . import away
from .dropping import stage_done
from .lines import UNKNOWN, fill, versions
from .reading import Working
from .results import said
from .state import Progress, Scene

WAITING_SCENES = 3
"""The most waiting scenes one visit plays, besides those a card brought (EN15)."""

type Ask = Effect | Move | CardId
"""A cost or gift, a scene's gives and takes, or a finished card to reopen. An effect whose `each` is something the story does,
a scene or an answer, is asked for as it happens."""


def picks(work: Working, light: Container[BeatId], just_back: bool) -> tuple[BeatId, ...]:
    """What this visit plays, in story order: every scene a card brought and the first few that were waiting, or just back from
    days away one of them all, a card's first. `light` has the scenes landing at light that may play now. Scenes that were picked and never read to the end come before these and take up
    the room."""
    ready = [b for b in work.catalogue.beats.values() if not b.at_once and _can_play(b, work, light)]
    brought = [b.id for b in ready if isinstance(b.lands, OnStage)]
    waiting = [b.id for b in ready if not isinstance(b.lands, OnStage)][:max(0, WAITING_SCENES - _unread(work, waiting=True))]
    plays = [*brought, *waiting][:max(0, 1 - _unread(work)) if just_back else None]
    return tuple(b.id for b in ready if b.id in plays)


def at_light(work: Working) -> tuple[Beat, ...]:
    """The scenes that wait for nothing but the first visit after a night."""
    return tuple(b for b in work.catalogue.beats.values() if isinstance(b.lands, OnVisit) and b.lands.light and _can_play(b, work, work.catalogue.beats))


def in_the_morning(work: Working) -> bool:
    """One of those that hasn't been told yet and has something to say."""
    return any(b.id not in work.story.seen and any(line.text for line in _lines(b, work)) for b in at_light(work))


def kept_back(work: Working) -> frozenset[BeatId]:
    """At a light: the scenes that would land now if the player were at home (ruling 1216)."""
    if not away.is_out(work):
        return frozenset()
    return frozenset(b.id for b in at_light(away.at_home(work)) if not b.light_only) - {b.id for b in at_light(work)}


def still_kept(work: Working, kept: Set[BeatId]) -> frozenset[BeatId]:
    """Those of `kept_back` that go on waiting as a visit ends. The first visit at home is the one they land on, so one whose `when` has
    ended by then waits for the next light, and one that found no room there stays."""
    out = away.is_out(work)
    return frozenset(name for name in kept if (beat := work.catalogue.beats.get(name)) is not None and _left(beat, work)
                     and (out or work.facts.holds(beat.when)))


def brought_since(work: Working, last: int) -> tuple[BeatId, ...]:
    """The scenes of what finished since `last`, in story order. What finished in that same second may be what the last request set going."""
    done = {OnStage(f.card, f.stage) for f in work.story.owed if f.at >= last}
    return tuple(b.id for b in work.catalogue.beats.values() if not b.at_once and b.lands in done and _can_play(b, work, ()))


def at_once(work: Working, light: Container[BeatId], played: tuple[BeatId, ...]) -> Beat | None:
    """The first `at_once` scene that can play now and hasn't in this visit (EN17)."""
    return next(_at_once(work, light, played), None)


def to_play(work: Working, light: Container[BeatId], progress: Progress) -> frozenset[BeatId]:
    """The scenes this visit still has, as far as the save tells now."""
    return frozenset((*progress.picks, *(b.id for b in _at_once(work, light, progress.played))))


def _at_once(work: Working, light: Container[BeatId], played: tuple[BeatId, ...]) -> Iterator[Beat]:
    return (b for b in work.catalogue.beats.values() if b.at_once and b.id not in played and _can_play(b, work, light))


def landing(work: Working) -> tuple[Beat, ...]:
    """What lands at this instant, in story order. All of it does, whatever the first of them changes (ruling 460), and a stretch that
    drops what waits as it opens in the same second doesn't stop it: playing takes it off `Story.dropped`."""
    return tuple(b for b in work.catalogue.lands_now if b.id not in work.story.seen and work.facts.holds(b.when))


def telling(work: Working) -> Scene | None:
    """The earliest scene that has landed, isn't told and isn't kept away. Its `when` isn't read again."""
    return next((s for s in work.story.landed if not _untellable(s, work)), None)


def tell(work: Working, scene: Scene) -> None:
    story = work.story
    work.change(replace(story, landed=tuple(s for s in story.landed if s is not scene), unshown=(*story.unshown, scene)))


def _untellable(scene: Scene, work: Working) -> bool:
    beat = work.catalogue.beats.get(scene.beat)
    if beat is None:
        return False
    chosen = {said.line for said in scene.lines}
    return kept_away(beat, work, tuple(x for lines in work.catalogue.lines.values() for x in lines if x.id in chosen))


def kept_away(beat: Beat, work: Working, lines: tuple[Line, ...] | None = None) -> bool:
    """The town is hushed (EN12), or somebody the scene can't do without is out on a job (EN19). `lines` are those of a scene that
    has already picked them."""
    if not work.facts.holds(beat.hush):
        return True
    lines = _lines(beat, work) if lines is None else lines
    speakers = {PersonId(line.who) for line in lines} & set(beat.who)
    needed = (speakers | set(beat.waits_for) | ({PLAYER} & set(beat.who))) - left_out(beat, work.facts, lines)
    jobs = {card for person in needed if (card := work.facts.busy(person)) is not None}
    return any(not works_past(work.catalogue, beat, work.catalogue.cards[card], work.facts) for card in jobs)


def left_out(beat: Beat, facts: Facts, lines: Iterable[Line], out: frozenset[PersonId] = frozenset()) -> frozenset[PersonId]:
    """Who isn't there: those its sheet leaves out (ruling 1209), and those `out` on a job (ruling 1305), whom only its picture goes by.
    Whoever says one of `lines`, the scene's own, always is."""
    return (out | frozenset(person for person, when in beat.leaves_out if facts.holds(when))) - {PersonId(line.who) for line in lines}


@dataclass(frozen=True)
class Played:
    work: Working
    scene: Scene
    asks: tuple[Ask, ...]


def play(before: Working, beat: Beat, store: Callable[[StoreId], Held]) -> Played:
    """Every version is picked, then what those lines and the scene set is applied, and only then are its gives, takes and
    `reopens` read. The words are filled then too."""
    for clear in beat.clears:
        if before.facts.holds(clear.when):
            before.clear(clear)
    begun = tuple(of_the_whole(m, store(m.store), before.catalogue.effects, before.facts) for m in beat.moves)
    lines, first, work = _lines(beat, before), beat.id not in before.story.seen, before.copy()
    applied, states = (*(line.sets for line in lines), beat.sets), work.story.states
    named = frozenset(name for sets in applied for name in sets)
    work.keep(_counts_of_a_place(beat, before))
    for sets in applied:
        work.put(sets)
    work.play(beat.id, first)
    work.undrop(beat.id)
    moves = tuple(b for m, b in zip(beat.moves, begun, strict=True) if work.facts.holds(m.when))
    moved = come_to(moves, store, lambda count: _count(work, count))
    reopened = tuple(card for when, card in beat.reopens if work.facts.holds(when))
    spoken = tuple(said(before, line, _words(before, work, line, moved)) for line in lines if line.text)
    was = {name: states[name] for name in sorted(named) if name in states}
    scene = Scene(beat.id, spoken, moved, first, was=was, unset=named - states.keys())
    if spoken:
        story, now = work.story, isinstance(beat.lands, OnInstant)
        work.change(replace(story, landed=(*story.landed, scene)) if now else replace(story, unshown=(*story.unshown, scene)))
    return Played(work, scene, (*moves, *reopened))


def _words(before: Working, after: Working, line: Line, moved: Mapping[StoreId, int]) -> str:
    """A number that the scene changes is said as the scene leaves it, and one that it ends as it was."""
    words = fill(after, line, moved)
    return fill(before, line, moved) if UNKNOWN in words else words


def _counts_of_a_place(beat: Beat, work: Working) -> list[StateId]:
    """What the game counts that a take from inside a place goes by. Both the take and what the scene sets can end the place, so a
    later line could no longer tell what it was."""
    return [state for move in beat.moves if move.inside for fact, name in sorted(move.when.reads)
            if fact is Fact.STATE and counted(work.catalogue.states[state := StateId(name)])]


def _can_play(beat: Beat, work: Working, light: Container[BeatId]) -> bool:
    return _left(beat, work) and _landed(beat, work, light) and work.facts.holds(beat.when) and not kept_away(beat, work)


def _left(beat: Beat, work: Working) -> bool:
    return beat.id not in work.story.dropped and (beat.repeats or beat.id not in work.story.seen)


def _landed(beat: Beat, work: Working, light: Container[BeatId]) -> bool:
    if isinstance(beat.lands, OnInstant):
        return False
    if not isinstance(beat.lands, OnStage):
        return not beat.lands.light or beat.id in light
    return stage_done(work.catalogue, work.facts, work.story, beat)


def _lines(beat: Beat, work: Working) -> tuple[Line, ...]:
    """A scene that `says` a state has the lines of its value, and none when it has no value (EN18)."""
    where = beat.id if beat.says is None else work.facts.value((Fact.STATE, beat.says))
    return () if where is None else versions(work.catalogue, str(where), work.facts)


def _unread(work: Working, waiting: bool = False) -> int:
    """`waiting` leaves out those a card brought. One that landed at its instant takes no room."""
    beats = (work.catalogue.beats[scene.beat] for scene in work.story.unshown if scene.beat in work.catalogue.beats)
    return sum(not b.at_once and not isinstance(b.lands, OnInstant) and not (waiting and isinstance(b.lands, OnStage)) for b in beats)


def _count(work: Working, name: StateId) -> int:
    return int(str(work.facts.value((Fact.STATE, name)) or 0))
