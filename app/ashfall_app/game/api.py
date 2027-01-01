"""The entry points. Everything outside the four packages calls these and catalogue_file.load_catalogue, and nothing else.

`now` is seconds since the save began. A `now` before the save's own time is read as the save's time."""
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..design.ids import PersonId
from ..economy import steps as economy
from ..economy.loads import brought
from ..economy.state import Finished
from ..economy.steps import Forecast, Stop
from ..engine.core.ids import CardId, LineKey
from ..story import steps as story
from ..story.state import RaidTold, Result, Said, Scene
from ..story.steps import cards_seen
from . import visits
from .actions import Action, Refusal, SceneShown, Why
from .calendar import Asks, Calendar, since
from .counts import Claim, claim, counted
from .doing import do
from .going import go, here, put
from .joint import settled
from .known import Seam
from .page import Ended, LastVisit, Look, looked, own_away, replied, told
from .save import Save
from .screen import View
from .views.choices import Party
from .show.ahead import ahead, runs_to, skills_beside, tried
from .show.happened import record
from .show.sound.credits import credits as credits
from .show.party import party as party_shown
from .show.people import said_page
from .show.desk import desk
from .show.tasks.everyday import had_used, jobs_shown, named, with_used
from .town import lesson, news, picked_gone, ran_out
from .show.seen import people_read
from .show.whole import shown
from .town.met import in_order, remembered
from .town.telling import timed
from .versions import SAVE_FORMAT
from .work import GoalView, SkillAheadView


@dataclass(frozen=True)
class Advanced:
    save: Save
    finished: tuple[Finished, ...]
    caught_up: bool
    """False: `stop` ended it early, at save.economy.time. Ask again."""


@dataclass(frozen=True)
class Visit:
    save: Save
    opened: bool
    """False: this is still the last visit, and only `lines` and scenes a card brought can be here."""
    away: int
    scenes: tuple[Scene, ...]
    """In the order they play, the coming-home scene's lines being in `coming_home`."""
    coming_home: tuple[Said, ...]
    lines: tuple[Said, ...]
    ended: tuple[Ended, ...]
    """Everything finished that this visit tells of, however long ago an `advance` reached it."""
    caught_up: bool
    """False: nothing was told yet and the visit hasn't begun. Ask again."""
    said: tuple[record.Kept, ...] = ()
    """For the record of what happened: store them with the save or not at all."""
    quiet: bool = False
    """Nothing but time has moved, and when the player was last seen."""


@dataclass(frozen=True)
class Done:
    save: Save
    scenes: tuple[Scene, ...]
    lines: tuple[Said, ...]
    said: tuple[record.Kept, ...] = ()
    """For the record of what happened: store them with the save or not at all."""


def new_save(catalogue: Catalogue, seed: int, first_dawn: int) -> Save:
    """`first_dawn` is from calendar.first_dawn, on the player's own clock."""
    save = Save(SAVE_FORMAT, seed, catalogue.digest, 0, Calendar(first_dawn), economy.begin(catalogue, first_dawn), story.begin(catalogue))
    return settled(save, catalogue, Seam())


def advance(save: Save, catalogue: Catalogue, now: int, stop: Stop | None = None) -> Advanced:
    """Moves time and nothing else: work, dawns, turns, cards finishing and their marks. Never a visit, so nothing is said and
    what waits for the player still waits. advance to a then b is advance to b."""
    gone = go(replace(save, made_under=catalogue.digest), catalogue, now, Seam(), stop)
    return Advanced(_pruned(gone.save), gone.finished, gone.there)


def visit(save: Save, catalogue: Catalogue, now: int, opened: bool, stop: Stop | None = None) -> Visit:
    """Advances, then looks in. `opened` is True when the page has just been opened; a visit also begins an hour after the last
    request. A dawn alone begins none: the page may be open with nobody at it, so `act` begins that one."""
    came = advance(save, catalogue, now, stop)
    if not came.caught_up:
        return Visit(came.save, False, 0, (), (), (), (), False)
    seen = _looked_in(came.save, catalogue, now, Asks.OPENS if opened else Asks.READS)
    save, told_now = record.heard(seen.save, catalogue, Seam())
    said = _said(seen, catalogue)
    save = _ordered(save, catalogue)
    quiet = save == replace(came.save, calendar=replace(came.save.calendar, last_seen=save.calendar.last_seen))
    return Visit(save, seen.began, seen.away, seen.scenes, said.coming_home, said.talk, said.ended, True, told_now, quiet)


def news_of(was: Save, came: Advanced, catalogue: Catalogue) -> tuple[frozenset[news.News], frozenset[news.News]]:
    """What came about while time moved from `was` to `came`, and what no longer holds."""
    before, after = news.stands(was, catalogue), news.stands(came.save, catalogue)
    return news.finished(came.finished, catalogue) | (after - before), news.STANDS - after


def untold(save: Save, catalogue: Catalogue) -> frozenset[str]:
    """The scenes that a player who opened the page now would be told, and the questions they would be asked, that they haven't been. It is
    tried on a copy."""
    seen = visit(save, catalogue, save.economy.time, True)
    return frozenset({*(scene.beat for scene in seen.scenes), *(seen.save.story.asked.keys() - save.story.asked.keys())})


def act(save: Save, catalogue: Catalogue, now: int, action: Action, after: int) -> Done | Refusal:
    """Visits, then applies `action` whole or not at all. The first action after a dawn begins a visit. `after` is the save's `actions`
    as the page last saw it; any other count is Refusal(STALE), but for the last action sent again, which is Done and changes
    nothing (counts.py). A refusal keeps no change, the visit's included. A card that the action finishes at once brings its scene with it."""
    match claim(save, action, after):
        case Claim.REPEAT:
            return Done(save, (), ())
        case Claim.OLD:
            return Refusal(Why.STALE)
        case Claim.NEW:
            pass
    seen = _looked_in(advance(save, catalogue, now).save, catalogue, now, Asks.ACTS)
    read = record.read_out(seen.save, catalogue, action.beat, Seam()) if isinstance(action, SceneShown) else ()
    given = do(seen.save, catalogue, action, Seam())
    if isinstance(given, Refusal):
        return given
    kept = lesson.learned(seen.save, replace(given.save, page=with_used(replied(given.save.page, given.lines), named(action))), catalogue, Seam())
    done = here(kept, catalogue, Seam())
    brought = _looked_in(done, catalogue, now, Asks.READS) if done.story.to_tell else visits.LookedIn(done, False)
    save, told_now = record.heard(record.dated(counted(brought.save, action), read), catalogue, Seam())
    return Done(_ordered(save, catalogue), (*seen.scenes, *brought.scenes), (*seen.lines, *given.lines, *brought.lines), (*read, *told_now))


def _ordered(save: Save, catalogue: Catalogue) -> Save:
    """With whoever a request finds met for the first time at the end of the order they were met in."""
    save = _pruned(save)
    order = in_order(save.page, desk(save, catalogue, Seam()).met_before, catalogue)
    return save if order == save.page.met_order else replace(save, page=replace(save.page, met_order=order))


def _pruned(save: Save) -> Save:
    """Without what was kept of what a trip brought, once the save tells of that trip no more (economy/loads/brought.py)."""
    told = (e.result.finish for e in save.page.last.ended if isinstance(e.result, Result))
    economy = brought.pruned(save.economy, {(f.card, f.at) for f in (*save.story.owed, *told)})
    return save if economy is save.economy else replace(save, economy=economy)


def _looked_in(save: Save, catalogue: Catalogue, now: int, asks: Asks) -> visits.LookedIn:
    """With what it told kept for the page, which an action's own answer has no room for."""
    save = had_used(replace(save, page=remembered(save.story, save.page, catalogue)), catalogue)
    seen = visits.visit(save, catalogue, now, asks, Seam())
    page = told(seen.save.page, seen.began, _said(seen, catalogue), seen.notes, story.kept_lines(catalogue), story.raid_lines(catalogue))
    page = timed(own_away(page, catalogue.line_ids) if seen.began else page, seen.save.story.unread, catalogue, now)
    save = jobs_shown(here(replace(seen.save, page=page), catalogue, Seam()), catalogue, Seam())
    return replace(seen, save=picked_gone.told(ran_out.told(save, catalogue, Seam()), catalogue, Seam()))


def _said(seen: visits.LookedIn, catalogue: Catalogue) -> LastVisit:
    """A raid line is news and no talk (ruling 612)."""
    raids, economy = story.raid_lines(catalogue), seen.save.economy
    line = tuple(s for s in seen.lines if s.line in raids)
    news = (RaidTold(line, economy.time if economy.raids.last is None else economy.raids.last),) if line else ()
    return LastVisit(seen.home, tuple(Ended(result, ()) for result in (*seen.results, *news)), tuple(s for s in seen.lines if s.line not in raids))


def look(save: Save, catalogue: Catalogue, now: int, look: Look, dismissed: frozenset[LineKey],
         shown: frozenset[LineKey] = frozenset()) -> Save:
    """What the player has opened, read or dismissed, and the replies and coming home that have been on screen. It isn't an action: it carries no count and moves none. A question that is
    looked at can be left from the next day on (EN28). Talk that is now shown for the first time sets what it sets (ruling 577),
    after time has been brought up to `now`, as before an action. So are the raids that a raid line told (ruling 599.5)."""
    look = replace(look, known=people_read(save, catalogue, look.read))
    owed = story.shown_sets(catalogue, [s.line for s in save.page.last.talk if s.line in shown & save.page.unseen])
    seen = cards_seen(save.story, look.questions, since(save.calendar))
    seen, raids = story.raid_heard(seen, shown)
    save = replace(save, story=seen, page=looked(save.page, look, dismissed, shown))
    if not owed and not raids:
        return _ordered(save, catalogue)
    save = advance(save, catalogue, now).save
    if raids:
        save = visits.raids_told(save, catalogue, raids, Seam())
    for sets in owed:
        save = put(save, catalogue, sets, Seam())
    return _ordered(here(save, catalogue, Seam()), catalogue)


def recorded(save: Save, catalogue: Catalogue) -> tuple[Save, tuple[record.Kept, ...]]:
    """What has been on screen and isn't in the record of what happened yet, to store with the save or not at all."""
    return record.heard(save, catalogue, Seam())


def view(save: Save, catalogue: Catalogue, refusal: Refusal | None = None) -> View:
    """Reads and changes nothing. With the words and names that `refusal` needs, which this save's own questions may not hold."""
    return shown(save, catalogue, Seam(), refusal)


def said_day(save: Save, page_id: str) -> int | None:
    """The day whose page of "What happened" this is. None: the town has no such page."""
    return next((day for day in save.page.days if said_page(day) == page_id), None)


def party(save: Save, catalogue: Catalogue, card: CardId, people: tuple[PersonId, ...]) -> Party | Refusal:
    """For the party as it is picked now, before anybody is sent. A Refusal is for the card; one person's is in the Party."""
    return party_shown(save, catalogue, card, people)


def forecast(save: Save, catalogue: Catalogue, until: int, trying: tuple[Action, ...] = (),
             stop: Stop | None = None, paced: bool = False, of: CardId | None = None) -> Forecast | Refusal:
    """When things land if nobody looks in, with `trying` applied first to a copy. It moves time as `advance` does, by the same steps,
    so what it says is what happens. It is slow on a full save: `stop` bounds the work, and Forecast.until says how far it got.
    `paced`: what lies past that has a time too, by the pace of the look (SC40). `of`: only this card's time is wanted."""
    copy = attempt(save, catalogue, trying)
    return copy if isinstance(copy, Refusal) else ahead(copy, catalogue, until, stop, paced, of)


def goals(save: Save, catalogue: Catalogue) -> tuple[GoalView, ...]:
    """What the player's own mix could be ended by in the queue, each with when it lands."""
    return runs_to(save, catalogue)


def skills(stood: Save, tried: Save, catalogue: Catalogue, found: Forecast) -> tuple[SkillAheadView, ...]:
    """When each skill's next level comes, in the save as it stands and in the copy. `found` is the paced forecast of the copy."""
    return skills_beside(stood, tried, catalogue, found)


def attempt(save: Save, catalogue: Catalogue, trying: tuple[Action, ...]) -> Save | Refusal:
    """A copy with the actions done, for a view of it. It counts none of them and begins no visit. An answer or a scene is refused."""
    return tried(save, catalogue, trying)
