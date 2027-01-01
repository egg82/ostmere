"""Time, from one instant to the next. The economy stops wherever the story has something to do, and the story has done it before
anything else moves."""
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..design.cards import Sets
from ..design.ids import StateId
from ..design.records import Beat
from ..engine.core.ids import StoreId
from ..economy.bill.first_day import began
from ..economy.bill.paying import unsettled
from ..economy.fires import Firing
from ..economy.loads import brought
from ..economy.nights.jars import JARS
from ..economy.loop import Over
from ..economy.state import Finished
from ..economy.steps import Dawn, Step, Stop, Watched
from ..economy.went import went
from ..story import steps
from ..story.state import Finish, Story
from ..story.watching import watched
from . import blanks, calendar
from .calendar import next_dawn, since
from .joint import facts_of, settled, taken_in
from .known import Seam
from .save import Save


@dataclass(frozen=True)
class Gone:
    save: Save
    finished: tuple[Finished, ...]
    there: bool
    """False: `stop` ended it, at save.economy.time."""


def go(save: Save, catalogue: Catalogue, to: int, seam: Seam, stop: Stop | None = None) -> Gone:
    """Up to `to` and through all that happens at it, a dawn included. At one instant it is what finishes, then the dawn, then what
    begins. A `to` before the save's own time is read as that. `stop` is asked after each step once time has moved, so some
    of the way is always made."""
    start, finished, over = save.economy.time, list[Finished](), None
    to = max(to, start)
    save = landed(settled(save, catalogue, seam), catalogue, seam)
    while True:
        due = next_dawn(save.calendar)
        step = seam.run(save.economy, catalogue, facts_of(save, catalogue, seam), min(to, due), save.seed, watched_in(save, catalogue), over)
        was, save = save, kept(replace(save, economy=step.economy, story=_counted(save.story, step)), catalogue, step, seam)
        over = _unnoticed(was, step, save)
        finished += [*step.earlier, *([step.finished] if step.finished else [])]
        if not step.stopped:
            if due > to:
                return Gone(save, tuple(finished), True)
            save = _dawned(save, catalogue, seam)
        if stop is not None and save.economy.time > start and stop():
            return Gone(save, tuple(finished), False)


def watched_in(save: Save, catalogue: Catalogue) -> frozenset[StateId]:
    """The counts to stop for. A bill that isn't settled is looked at whenever time stops, so while there is one all of them are."""
    return catalogue.settles_by if unsettled(save.economy) else watched(save.story, catalogue)


def _unnoticed(was: Save, step: Step, now: Save) -> Over | None:
    """The finish, if nothing came of it but the count and the time of the last finish that waits to be told. Then the
    same again would bring nothing more, and the economy may take many in one step."""
    done, owed = step.finished, was.story.owed
    if done is None or not owed:
        return None
    return step.over if now == replace(was, economy=step.economy, story=_with_last(was.story, done)) else None


def _counted(story: Story, step: Step) -> Story:
    """With the last of the finishes that the economy went on from, where it stopped for something else."""
    return _with_last(story, step.earlier[-1]) if step.earlier and not step.finished else story


def _with_last(story: Story, done: Finished) -> Story:
    """One more of the finish that waits to be told, of which nothing came."""
    return replace(story, owed=(*story.owed[:-1], replace(story.owed[-1], stage=done.stage, at=done.at)))


def here(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """All that can begin or finish at this very instant, with somebody looking in: what stops one step short finishes too (EN51)."""
    save = go(save, catalogue, save.economy.time, seam).save
    while stopped_short(save):
        step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), (Watched(),))
        save = go(kept(replace(save, economy=step.economy), catalogue, step, seam), catalogue, save.economy.time, seam).save
    return save


def stopped_short(save: Save) -> bool:
    return any(state.held for state in save.economy.cards.values())


def kept(save: Save, catalogue: Catalogue, step: Step, seam: Seam) -> Save:
    """What the economy stopped for, or a dawn or a visit brought, taken into the story."""
    had = save.economy
    if done := step.finished:
        told = steps.card_done(save.story, catalogue, facts_of(save, catalogue, seam), Finish(done.card, done.stage, done.outcome, done.at, done.pays),
                               since(save.calendar), went(done.card, done.trip, done.settings))
        save = taken_in(save, catalogue, told, seam)[1]
    for sets in step.sets:
        save = put(save, catalogue, sets, seam)
    save = settled(save, catalogue, seam)
    if done:   # jars are counted by the story and poured as the town settles
        save = replace(save, economy=brought.gained(had, save.economy, catalogue.cards[done.card], StoreId(JARS)))
    return landed(save, catalogue, seam)


def put(save: Save, catalogue: Catalogue, sets: Sets, seam: Seam) -> Save:
    """States that something outside a step of the story sets, and what that settles."""
    told = steps.put(save.story, catalogue, facts_of(save, catalogue, seam), sets, since(save.calendar))
    return settled(replace(save, story=told.story), catalogue, seam)


def landed(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """Every scene whose instant this is, played now with all it does (ruling 460), and those that these bring. `save` is settled.
    What the town is given at this instant counts first: a scene for an empty store isn't for one about to be filled."""
    while catalogue.lands_now and _landing(save, catalogue, seam):
        step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), (Firing(),))
        save = settled(replace(save, economy=step.economy), catalogue, seam)
        if not (beats := _landing(save, catalogue, seam)):
            break
        for beat in beats:
            save = _landed(save, catalogue, beat, seam)
    return save


def _landing(save: Save, catalogue: Catalogue, seam: Seam) -> tuple[Beat, ...]:
    return steps.landing(save.story, catalogue, facts_of(save, catalogue, seam), since(save.calendar))


def _landed(save: Save, catalogue: Catalogue, beat: Beat, seam: Seam) -> Save:
    known, facts = seam.known(save.economy, catalogue), facts_of(save, catalogue, seam)
    told = steps.land(save.story, catalogue, facts, beat, since(save.calendar), lambda store: known.store(store, facts),
                      blanks.numbers(save, catalogue, seam))
    save = replace(save, page=replace(save.page, happened={**save.page.happened, beat.id: save.economy.time}))
    return settled(taken_in(save, catalogue, told, seam)[1], catalogue, seam)


def _dawned(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """The calendar's day, the story's, and then what the night did and the dawn brings."""
    day = calendar.dawn(save.calendar)
    save = replace(save, calendar=day.calendar)
    told = steps.turn(save.story, catalogue, facts_of(save, catalogue, seam), since(save.calendar), day.visited)
    save = settled(taken_in(save, catalogue, told, seam)[1], catalogue, seam)
    first = calendar.bill_day(day.calendar, save.story.season.turned, began(save.economy))
    paid = calendar.paid_on(day.calendar, first)
    due = frozenset(what for what, is_so in ((Dawn.VISITED, day.visited), (Dawn.SEEN_WEEK, calendar.seen_week(day.calendar)),
                                         (Dawn.TURN, day.turn), (Dawn.FIRST_DAYS, calendar.first_days(day.calendar, first)), (paid, True)) if what and is_so)
    step = seam.dawn(save.economy, catalogue, facts_of(save, catalogue, seam), due, save.seed)
    return kept(replace(save, economy=step.economy), catalogue, step, seam)
