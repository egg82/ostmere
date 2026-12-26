"""The same visits by the sheets' own reader (tools/reset_sheets) and by the game. The reader plays on; before each of its visits' scenes
its run is copied into a save, and the game plays the visit from there."""
from collections.abc import Callable, Mapping
from copy import deepcopy
from dataclasses import dataclass, replace
from random import Random

import sheet_model
from sheet_model import Record, Run, Sheet
from sheet_play import Table
from sheet_walk import one_visit
from sheet_words import holds

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.design.records import OnStage
from ashfall_app.engine.core.ids import CardId, LineKey, OfferId
from ashfall_app.game.calendar import DAY, Asks, Calendar
from ashfall_app.game.save import Save
from ashfall_app.game.visits import visit
from ashfall_app.story.state import Asked, Finish, Since
from tests.story.reader_rules import RULES, Ruled, last_look
from tests.story.small import World, names, new

LONG_AGO = 60
"""Days before the first visit compared when everything in the earlier stretches happened."""
VISITS = (0, 0, 0, 3, 0, 0, 14, 0, 60)
"""Days away before each visit compared. Each later return comes once `just_back` can hold again."""
MISSED = 0.2
FINISHED = "352"
"""The reader's own list of what was finished leaves out a card that repeats, and keeps what an earlier return told. The comparison
gives it the list of this absence."""
CALENDAR = (StateId("away"), StateId("just_back"))


@dataclass(frozen=True)
class Compared:
    away: int
    by_rules: tuple[tuple[str, ...], ...]
    """The reader's, then with each of reader_rules.RULES added to it."""
    game: tuple[str, ...]
    reader: tuple[str, ...] = ()
    home: tuple[str, ...] = ()
    """The game's coming-home lines, and the reader's (EN25)."""
    reader_home: tuple[str, ...] = ()
    by_its_own_list: tuple[str, ...] = ()
    """The reader's coming-home lines with FINISHED left out."""

    def why(self) -> list[str]:
        """The rules that change what the reader plays, and `fault` if the game's differs from the reader's with all of them."""
        changed = [rule for rule, before, after in zip(RULES, self.by_rules[:-1], self.by_rules[1:], strict=True) if before != after]
        if self.by_its_own_list != self.reader_home:
            changed.append(FINISHED)
        same = self.game == self.by_rules[-1] and self.reader == self.by_rules[0] and self.home == self.reader_home
        return [*changed, *([] if same else ["fault"])]


class Economy(World):
    """The reader's run, as what the economy knows."""

    def __init__(self, run: Run, out: Mapping[str, str]) -> None:
        super().__init__(out=dict(out))
        self.run = run

    def value(self, name: Name) -> Value | frozenset[str]:
        if name[0] is Fact.UNPAID:
            return False   # the reader's players pay every bill
        got = self.run.value(name[0].value, name[1])
        return frozenset(got) if isinstance(got, list) else got


class Watched(Table):
    """The reader's table. Each visit is handed to `game` as the scenes are about to be picked, and what both played is kept."""

    def __init__(self, sheets: list[Sheet], run: Run, game: Callable[["Watched"], Compared]) -> None:
        self.game, self.compared = game, list[Compared]()
        self.finished, self.played, self.home, self.own_home = list[Finish](), list[str](), list[str](), list[str]()
        self.away_before = self.away_now = 0
        self.copied: Compared | None = None
        super().__init__(sheets, run)

    def visit(self, order: list[str], away: int = 0) -> str:
        self.finished, self.played, self.home, self.own_home, self.copied = [], list[str](), list[str](), list[str](), None
        self.away_before, self.away_now = int(str(self.run.states["away"])), away
        page = super().visit(order, away)
        assert self.copied is not None
        self.compared.append(replace(self.copied, reader=tuple(self.played), reader_home=tuple(self.home), by_its_own_list=tuple(self.own_home)))
        return page

    def finish(self, card: Record, stage: int) -> None:
        super().finish(card, stage)
        self.finished.append(Finish(CardId(card["id"]), stage, None, _now(self.run)))

    def say(self, where: str) -> None:
        if where == "return":
            self.copied = self.game(self)
            self.own_home = self._shown(where)
            kept, self.built = self.built, self._finished()
            self.home = self._shown(where)
            self.built = kept
        super().say(where)

    def _shown(self, where: str) -> list[str]:
        return [x["id"] for x in self.slot(where) if self.words(x)]

    def _finished(self) -> list[str]:
        stages = {c["id"]: c["stages"] for s in self.sheets for c in s["play"]}
        return [f.card for f in self.finished if f.stage >= (stages[f.card] or 1)]

    def scenes(self) -> None:
        self.copied = self.copied or self.game(self)
        super().scenes()

    def scene(self, beat: Record) -> None:
        self.played.append(beat["id"])
        super().scene(beat)


def compare(made: Catalogue, sheets: list[Sheet], seed: int = 0) -> list[Compared]:
    """The last of `sheets`, from the day it opens, by somebody who does every job. Player 0 has seen every scene before it. Any other
    has missed some of the two stretches before, so that older scenes wait too."""
    book = _upto(made, sheets)
    run = Run(day=LONG_AGO - 0.5, visited=list(range(LONG_AGO)))
    opened = [replace(s, head=s.head | {"opens": "always"}) for s in sheets]
    ruled = Ruled(opened, deepcopy(run))
    table = Watched(opened, run, lambda t: _game(book, t, ruled))
    run.at["start"] = (0, 0)
    order, rng = [c["id"] for s in sheets for c in s["play"]], Random(f"{seed} {sheets[-1].id}")
    for sheet in sheets[:-1]:
        missed = [b["id"] for b in sheet["beats"] if seed and sheet in sheets[-3:] and rng.random() < MISSED]
        lived(run, sheet, missed)
    for away in VISITS:
        one_visit(table, rng, 0.0, order, away)
    return table.compared


def lived(run: Run, sheet: Sheet, missed: list[str]) -> None:
    """Every scene seen but those `missed`, every question answered with the first answer there was, every card done."""
    for beat in (b for b in sheet["beats"] if b["id"] not in missed):
        run.seen.append(beat["id"])
        run.at[beat["id"]] = (0, 0)
        run.put(beat["sets"])
    for offer in sheet["offers"]:
        able = [a for a in offer["answers"] if holds(a.get("when", "always"), run)]
        run.at[offer["id"]] = (0, 0)
        run.put((able or offer["answers"])[0]["sets"])
    for card in sheet["play"]:
        run.stages[card["id"]] = card["stages"] or 1
        run.at[card["id"]] = (0, 0)


def _upto(made: Catalogue, sheets: list[Sheet]) -> Catalogue:
    ids = {s.id for s in sheets}
    return replace(made, stretches=tuple(s for s in made.stretches if s.id in ids),
                   beats={i: b for i, b in made.beats.items() if b.stretch in ids})


def _game(book: Catalogue, table: Watched, ruled: Ruled) -> Compared:
    jobs = {p: c["id"] for c in table.cards() if table.run.stages.get(c["id"], 0) < (c["stages"] or 1) for p in table.run.sent.get(c["id"], [])}
    got = visit(_save(book, table), book, _now(table.run), Asks.OPENS, Economy(table.run, jobs).seam())
    return Compared(table.away_now, ruled.by_rules(table.run, jobs), tuple(names(got)), home=tuple(x.line for x in got.home))


def _untold(book: Catalogue, run: Run, finished: list[Finish]) -> list[Finish]:
    """What was done before this visit, on whose stage a scene still waits."""
    waiting = {b.lands for b in book.beats.values() if isinstance(b.lands, OnStage) and b.id not in run.seen}
    now = {OnStage(f.card, f.stage) for f in finished}
    return [Finish(at.card, at.stage, None, 0) for at in sorted(waiting - now, key=str) if run.stages.get(at.card, 0) >= at.stage]


def _now(run: Run) -> int:
    return int(run.day * DAY) + 60


def _save(book: Catalogue, table: Watched) -> Save:
    """The save as the visit begins, after the work the reader puts before its scenes."""
    run, save = table.run, new(book)
    today = int(run.day)
    away = table.away_now or int(table.morning())
    looked = len(run.visited) - int(table.morning())
    calendar = Calendar(DAY, today, today, visited_days=(*range(looked - 1), today - away), away=table.away_before,
                        last_seen=_now(run) - (away * DAY or DAY // 2))
    since = {name: Since(today - int(run.day - day), visited) for name, (day, visited) in run.at.items()}
    states = {StateId(k): v for k, v in run.states.items() if k not in CALENDAR and k not in run.rules}   # the reader reads a rule, never these
    story = replace(
        save.story, states=_plain(states), fixed=_plain({StateId(k): v for k, v in run.kept.items()}),
        seen={BeatId(b): since[b] for b in run.seen}, since=since, owed=(*_untold(book, run, table.finished), *table.finished),
        asked={OfferId(o): Asked(since[o]) for o in run.asked}, said=frozenset(LineKey(x) for x in run.said),
        opened=frozenset(s.id for s in book.stretches), season=replace(save.story.season, looked_in=last_look(run)))
    return replace(save, calendar=calendar, story=story)


def _plain(states: Mapping[StateId, sheet_model.Value]) -> dict[StateId, Value]:
    return {k: v for k, v in states.items() if not isinstance(v, list)}
