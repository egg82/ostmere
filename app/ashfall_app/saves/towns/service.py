"""Towns on Postgres (interface.py). No lock is held and no connection kept while the game works: a request reads the row, works, and
writes only if the row is still the one it read (db/towns.py `land`). If it isn't, somebody else's request landed first, and this
one begins again from what that one left. So a request is done when its write is committed, and one that lost has done nothing.

Two pages that act in turn can't undo each other: every action names the count it was made against (game/counts.py), which is asked of
the row that the write goes over."""
import secrets
from collections.abc import Callable
from dataclasses import dataclass, replace

from sqlalchemy import Engine

from ... import logs
from ...accounts import limits
from ...clock import Clock
from ...db import towns as rows
from ...db import unit
from ...design.catalogue import Catalogue
from ...engine.core.ids import CardId
from ...game import api, calendar
from ...game.actions import Action, Refusal, Why
from ...game.save import Save, SaveFormatError, encode
from ...game.show.happened.record import Kept
from ...game.show.seen import card_looks, pages_there, people_drawn
from ...game.told import DaySpoken
from ..wall import game_now, wall_budget
from .interface import ActionsLimited, Behind, NoTown, Now, Refused, Seen, Timed, Tried, TownUnavailable
from . import record
from .phases import log, phase, who
from .stored import read

TRIES = 6
"""Every try that loses is another request that landed. Two pages, each with an open, an act and a look under way, are six."""


AHEAD = calendar.DAY
"""How far a preview looks. What lies past it goes by its pace (SC40)."""


@dataclass(frozen=True)
class Worked[T]:
    answer: T
    save: Save | None
    """What to store. None: nothing changed."""
    acted: bool = False
    said: tuple[Kept, ...] = ()
    """For the record of what happened, stored with the save or not at all."""
    quiet: bool = False
    """Only time has moved, so a request in flight on the same row has nothing to do again."""


@dataclass(frozen=True)
class Read:
    save: Save
    now: int


class PgTowns:
    def __init__(self, engine: Engine, catalogue: Catalogue, clock: Clock,
                 stop_for: Callable[[], Callable[[], bool]] = wall_budget, seed: Callable[[], int] = lambda: secrets.randbits(63)) -> None:
        """`stop_for` is called once for each request, as it begins, tries again included."""
        self._engine, self._catalogue, self._clock, self._stop_for, self._seed = engine, catalogue, clock, stop_for, seed
        self._newest = dict[tuple[int, bool | None], object]()
        """What each account asked for last on each side of the mix editor: its preview of the mix as saved (True), its other previews
        (False), the times of the share keys (None), and an action, which counts for all. An open doesn't: the page opens the town every few seconds by itself."""

    def catalogue(self) -> Catalogue:
        return self._catalogue

    def begin(self, account_id: int, second_of_day: int) -> Now | Behind:
        new = api.new_save(self._catalogue, self._seed(), calendar.first_dawn(second_of_day))
        with phase("begin", account_id) as told, unit.begin(self._engine) as conn:
            told["began"] = rows.begin(conn, account_id, written(new), self._clock())
        return self.open(account_id, True)

    def open(self, account_id: int, opened: bool, row: rows.TownRow | None = None) -> Now | Behind:
        stop = self._stop_for()

        def work(read: Read) -> Worked[Now | Behind]:
            with phase("forward", account_id, since_s=read.now - read.save.economy.time) as told:
                seen = api.visit(read.save, self._catalogue, read.now, opened, stop)
                told |= {"caught_up": seen.caught_up, "began": seen.opened, "scenes": len(seen.scenes), "ended": len(seen.ended)}
            if not seen.caught_up:
                return Worked(self._behind(account_id, read, seen.save), seen.save)
            return Worked(Now(seen.save), seen.save, said=seen.said, quiet=seen.quiet)

        return self._landed(account_id, "open", row, work)

    def act(self, account_id: int, action: Action, after: int, row: rows.TownRow | None = None) -> Now | Behind | Refused:
        stop, kind = self._stop_for(), type(action).__name__
        self._cut(account_id)

        def work(read: Read) -> Worked[Now | Behind | Refused]:
            with phase("forward", account_id, since_s=read.now - read.save.economy.time) as told:
                came = api.advance(read.save, self._catalogue, read.now, stop)
                told |= {"caught_up": came.caught_up, "ended": len(came.finished)}
            if not came.caught_up:
                return Worked(self._behind(account_id, read, came.save), came.save)
            with phase("act", account_id, kind=kind, after=after, actions=came.save.actions) as told:
                done = api.act(came.save, self._catalogue, read.now, action, after)
                if isinstance(done, Refusal):
                    told["result"] = done.why.value
                    return Worked(Refused(done, came.save), None)
                new = done.save.actions != came.save.actions
                told |= {"result": "done" if new else "repeat", "lines": len(done.lines), "scenes": len(done.scenes)}
            return Worked(Now(done.save), done.save if new else None, acted=new, said=done.said)

        return self._landed(account_id, "act", row, work)

    def stored(self, account_id: int) -> Save:
        return self._read(account_id)[1].save

    def look(self, account_id: int, seen: Seen, row: rows.TownRow | None = None) -> None:
        def work(read: Read) -> Worked[None]:
            with phase("look", account_id, cards=len(seen.cards), dismissed=len(seen.dismissed), shown=len(seen.shown), people=len(seen.people)):
                look = replace(seen.look, cards=card_looks(read.save, self._catalogue, seen.cards),
                               read=pages_there(read.save, self._catalogue, seen.pages), people=people_drawn(read.save, self._catalogue, seen.people))
                after, said = api.recorded(api.look(read.save, self._catalogue, read.now, look, seen.dismissed, seen.shown), self._catalogue)
            return Worked(None, None if after == read.save else after, said=said)

        self._landed(account_id, "look", row, work, visited=False)

    def read(self, account_id: int, after: int) -> Now | Behind | Refused:
        return self._moved(account_id, after, self._stop_for())

    def attempt(self, account_id: int, trying: tuple[Action, ...], after: int, as_saved: bool) -> Tried | Behind | Refused:
        stop, outrun = self._stop_for(), self._outrun(account_id, as_saved)
        now = self._moved(account_id, after, stop)
        if not isinstance(now, Now):
            return now
        with phase("ahead", account_id, trying=len(trying)) as told:
            copy = api.attempt(now.save, self._catalogue, trying)
            if isinstance(copy, Refusal):
                told["result"] = copy.why.value
                return Refused(copy, now.save)
            to = copy.economy.time + AHEAD
            found = api.forecast(copy, self._catalogue, to, stop=lambda: stop() or outrun(), paced=True)
            assert not isinstance(found, Refusal), "nothing was tried in it"
            told |= {"result": "done", "ahead_s": found.until - copy.economy.time, "landings": sum(x.at is not None for x in found.landings)}
        return Tried(copy, found, now.save, found.until >= to)

    def times(self, account_id: int, card: CardId, trying: tuple[Action, ...], after: int) -> Timed | Behind | Refused:
        stop, outrun = self._stop_for(), self._outrun(account_id, None)
        now = self._moved(account_id, after, stop)
        if not isinstance(now, Now):
            return now
        over = lambda: stop() or outrun()

        def one(action: Action) -> tuple[int | None, int] | None:
            if over():
                return None
            found = api.forecast(now.save, self._catalogue, now.save.economy.time + AHEAD, (action,), stop=over, paced=True, of=card)
            if isinstance(found, Refusal):
                return None
            return next(((x.at, found.until) for x in found.landings if x.card == card), None)

        with phase("ahead", account_id, trying=len(trying)) as told:
            each = tuple(one(action) for action in trying)
            told |= {"result": "done", "told": sum(x is not None for x in each)}
        return Timed(each)

    def _outrun(self, account_id: int, as_saved: bool | None) -> Callable[[], bool]:
        """Whether the account has asked for something that replaces this preview since this call. It looks no further then: nobody
        waits for it, and it would take the time that the next request needs."""
        side = (account_id, as_saved)
        mine = self._newest[side] = object()
        return lambda: self._newest[side] is not mine

    def _cut(self, account_id: int) -> None:
        for as_saved in (False, True, None):
            self._newest[account_id, as_saved] = object()

    def _moved(self, account_id: int, after: int, stop: Callable[[], bool]) -> Now | Behind | Refused:
        _, read = self._read(account_id)
        unit.release()
        with phase("forward", account_id, since_s=read.now - read.save.economy.time) as told:
            came = api.advance(read.save, self._catalogue, read.now, stop)
            told["caught_up"] = came.caught_up
        if not came.caught_up:
            return Behind(read.save, came.save.economy.time, read.now)
        return Refused(Refusal(Why.STALE), came.save) if came.save.actions != after else Now(came.save)

    def _landed[T](self, account_id: int, asked: str, row: rows.TownRow | None, work: Callable[[Read], Worked[T]], visited: bool = True) -> T:
        """`work` on the row as it is, and its save stored over that very row. `row`: as the request has read it already, for the first
        try. `visited`: the player is here, stamped for reminders by
        the statement that stores it."""
        for tried in range(1, TRIES + 1):
            row, read = self._read(account_id, row)
            unit.release()
            done = work(read)
            if done.save is None or self._stored(account_id, row.rev, done, done.save, visited):
                return done.answer
            row = None
            logs.info(log, "town.retry", account=who(account_id), asked=asked, tried=tried, most=TRIES)
        raise TownUnavailable(f"other requests landed first {TRIES} times")

    def _read(self, account_id: int, row: rows.TownRow | None = None) -> tuple[rows.TownRow, Read]:
        """`row`: read already, so this only decodes it."""
        with phase("load", account_id) as told:
            if row is None:
                with unit.read(self._engine) as conn:
                    row = rows.town(conn, account_id)
            if row is None:
                raise NoTown(f"account {who(account_id)} has no town")
            told |= {"rev": row.rev, "chars": len(row.state)}
            try:
                save = read(row.state, self._catalogue)
            except SaveFormatError as ex:
                raise TownUnavailable("this build can't read the save") from ex
        return row, Read(save, game_now(row.started_at, self._clock(), save.economy.time))

    def day(self, account_id: int, day: int) -> tuple[DaySpoken, ...]:
        with phase("day", account_id, day=day) as told:
            with unit.read(self._engine) as conn:
                found = rows.said_on(conn, account_id, day)
            told["lines"] = len(found)
        return tuple(record.read(line) for line in found)

    def _stored[T](self, account_id: int, rev: int, done: Worked[T], save: Save, visited: bool) -> bool:
        with phase("save", account_id, rev=rev, actions=save.actions, said=len(done.said)) as told:
            new, now = written(save), self._clock()
            told["chars"] = len(new.state)
            with unit.single(self._engine) as conn:
                landed = rows.land(conn, account_id, rev, new, now, quiet=done.quiet, visited=visited,
                                   lines=[(x.day, record.write(x.line)) for x in done.said],
                                   asked=limits.decision(f"town:{account_id}") if done.acted else None)
            told["stored"] = landed.stored
            if landed.full is not None and (limited := limits.reached(landed.full, now)) is not None:
                raise ActionsLimited(limited.retry_after_s)
        return landed.stored

    def _behind(self, account_id: int, read: Read, reached: Save) -> Behind:
        at = reached.economy.time
        logs.info(log, "town.catching_up", account=who(account_id), gained_s=at - read.save.economy.time, behind_s=read.now - at)
        return Behind(read.save, at, read.now)


def written(save: Save) -> rows.Written:
    return rows.Written(encode(save), save.actions, save.economy.time)
