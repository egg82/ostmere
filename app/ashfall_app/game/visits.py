"""Looking in: the calendar, then the story a step at a time, the economy applying what each step asks before the next. Time has
already been brought up to `now`."""
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..design.ids import BeatId
from ..economy.steps import Change, LightCame, RaidsTold, SeasonTurned, VisitBegan
from ..story import steps
from ..story.reading import SEASON
from ..story.state import Progress, Result, Said, Scene
from ..story.steps import Arrival, Told
from . import blanks
from .calendar import LONG_AWAY, Asks, look_in, since
from .going import here, kept, landed, stopped_short
from .joint import facts_of, settled, taken_in
from .known import Seam
from .save import Save

KEPT_BACK = "light:"
"""A tally with a scene's id after it: it was due at a light while only the player's being out kept it back (ruling 1216)."""


@dataclass(frozen=True)
class LookedIn:
    save: Save
    began: bool
    """False: this is still the last visit, and only what a card that finished in it brought and what has landed is told."""
    away: int = 0
    home: tuple[Said, ...] = ()
    scenes: tuple[Scene, ...] = ()
    results: tuple[Result, ...] = ()
    lines: tuple[Said, ...] = ()
    notes: tuple[Said, ...] = ()


def visit(save: Save, catalogue: Catalogue, now: int, asks: Asks, seam: Seam) -> LookedIn:
    last = save.calendar.last_seen
    look = look_in(save.calendar, now, asks)
    save = replace(save, calendar=look.calendar)
    if stopped_short(save):
        save = here(save, catalogue, seam)
    if not look.began and not save.story.to_tell:
        return LookedIn(save, False)
    calendar = look.calendar
    if look.began:   # the last visit's talk goes, and what of it was never on screen can be picked by this one
        save = replace(save, story=steps.unsaid(save.story, catalogue, save.page.unseen))
    raids = save.economy.raids.untold
    save = landed(settled(save, catalogue, seam), catalogue, seam)
    if look.after_night and any(card.at_dawn for card in catalogue.cards.values()):
        save = here(_applied(save, catalogue, (LightCame(),), seam), catalogue, seam)
    if look.began and catalogue.bill:
        save = _applied(save, catalogue, (VisitBegan(),), seam)
    kept = _kept_back(save, catalogue, look.after_night, seam) if look.began else frozenset[BeatId]()
    arrival = Arrival(since(calendar), look.began and calendar.away >= LONG_AWAY, calendar.just_back,
                      catalogue.beats if look.after_night else kept, raids, last, look.began)
    told, progress, turns = list[Told](), None, save.story.season.turns
    while not told or told[-1].more:
        step, save = _step(save, catalogue, arrival, progress, seam)
        told.append(step)
        progress = step.progress
    if save.story.season.turns != turns:
        by = next((s.beat for t in reversed(told) for s in t.scenes if SEASON in catalogue.beats[s.beat].sets), None)
        save = _applied(save, catalogue, (SeasonTurned(by),), seam)
    if kept:
        save = _keeping(save, catalogue, kept - {s.beat for t in told for s in t.scenes}, seam)
    return LookedIn(save, look.began, calendar.away, told[0].home, tuple(s for t in told for s in t.scenes),
                    tuple(r for t in told for r in t.results), tuple(line for t in told for line in t.lines),
                    tuple(note for t in told for note in t.notes))


def _kept_back(save: Save, catalogue: Catalogue, after_night: bool, seam: Seam) -> frozenset[BeatId]:
    """As the visit's scenes are picked: what earlier lights left, and what this one does."""
    kept = frozenset(BeatId(name.removeprefix(KEPT_BACK)) for name in save.economy.tallies if name.startswith(KEPT_BACK))
    return kept | steps.kept_back(save.story, catalogue, facts_of(save, catalogue, seam), since(save.calendar)) if after_night else kept


def _keeping(save: Save, catalogue: Catalogue, kept: frozenset[BeatId], seam: Seam) -> Save:
    still = steps.still_kept(save.story, catalogue, facts_of(save, catalogue, seam), since(save.calendar), kept)
    tallies = {name: n for name, n in save.economy.tallies.items() if not name.startswith(KEPT_BACK)}
    return replace(save, economy=replace(save.economy, tallies=tallies | {KEPT_BACK + name: 1 for name in sorted(still)}))


def _step(save: Save, catalogue: Catalogue, arrival: Arrival, progress: Progress | None, seam: Seam) -> tuple[Told, Save]:
    known, facts = seam.known(save.economy, catalogue), facts_of(save, catalogue, seam)
    told = steps.arrive(save.story, catalogue, facts, arrival, progress, lambda store: known.store(store, facts),
                        blanks.numbers(save, catalogue, seam))
    told, save = taken_in(save, catalogue, told, seam)
    return told, landed(save, catalogue, seam)


def raids_told(save: Save, catalogue: Catalogue, raids: int, seam: Seam) -> Save:
    """The line that tells the oldest `raids` has been on screen."""
    return _applied(save, catalogue, (RaidsTold(raids),), seam)


def _applied(save: Save, catalogue: Catalogue, changes: tuple[Change, ...], seam: Seam) -> Save:
    if not changes:
        return save
    step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), changes)
    return kept(replace(save, economy=step.economy), catalogue, step, seam)
