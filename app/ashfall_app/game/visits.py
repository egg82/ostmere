"""Looking in: the calendar, then the story a step at a time, the economy applying what each step asks before the next. Time has
already been brought up to `now`."""
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..economy.steps import CardsShown, Change, LightCame, RaidsTold, SeasonTurned, VisitBegan
from ..story import steps
from ..story.reading import SEASON
from ..story.state import Progress, Result, Said, Scene
from ..story.steps import Arrival, Told
from ..story.talk import NO_CART
from . import blanks
from .calendar import LONG_AWAY, Asks, look_in, since
from .going import here, kept, landed, stopped_short
from .joint import facts_of, settled, taken_in
from .known import Seam
from .save import Save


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
    arrival = Arrival(since(calendar), look.began and calendar.away >= LONG_AWAY, calendar.just_back, look.after_night,
                      save.economy.raids.untold, last, look.began)
    save = landed(settled(save, catalogue, seam), catalogue, seam)
    if look.after_night and any(card.at_dawn for card in catalogue.cards.values()):
        save = here(_applied(save, catalogue, (LightCame(),), seam), catalogue, seam)
    if look.began and catalogue.bill:
        save = _applied(save, catalogue, (VisitBegan(),), seam)
    told, progress, turns = list[Told](), None, save.story.season.turns
    while not told or told[-1].more:
        step, save = _step(save, catalogue, arrival, progress, seam)
        told.append(step)
        progress = step.progress
    if save.story.season.turns != turns:
        by = next((s.beat for t in reversed(told) for s in t.scenes if SEASON in catalogue.beats[s.beat].sets), None)
        save = _applied(save, catalogue, (SeasonTurned(by),), seam)
    if look.began and save.economy.raids.took in NO_CART and save.story.raid_waits is None:   # no line names it, and the next raid mustn't wait
        save = raids_told(save, catalogue, 1, seam)
    save = _shown(save, catalogue, seam)
    return LookedIn(save, look.began, calendar.away, told[0].home, tuple(s for t in told for s in t.scenes),
                    tuple(r for t in told for r in t.results), tuple(line for t in told for line in t.lines),
                    tuple(note for t in told for note in t.notes))


def _step(save: Save, catalogue: Catalogue, arrival: Arrival, progress: Progress | None, seam: Seam) -> tuple[Told, Save]:
    known, facts = seam.known(save.economy, catalogue), facts_of(save, catalogue, seam)
    told = steps.arrive(save.story, catalogue, facts, arrival, progress, lambda store: known.store(store, facts),
                        blanks.numbers(save, catalogue, seam))
    told, save = taken_in(save, catalogue, told, seam)
    return told, landed(save, catalogue, seam)


def raids_told(save: Save, catalogue: Catalogue, raids: int, seam: Seam) -> Save:
    """The line that tells the oldest `raids` has been on screen."""
    return _applied(save, catalogue, (RaidsTold(raids),), seam)


def _shown(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """What the economy learns the player has now been told and shown."""
    cards = seam.known(save.economy, catalogue).on_screen(facts_of(save, catalogue, seam))
    return _applied(save, catalogue, (CardsShown(cards),) if cards else (), seam)


def _applied(save: Save, catalogue: Catalogue, changes: tuple[Change, ...], seam: Seam) -> Save:
    if not changes:
        return save
    step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), changes)
    return kept(replace(save, economy=step.economy), catalogue, step, seam)
