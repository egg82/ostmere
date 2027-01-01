"""The sheets' own reader with the rules it hasn't got, written from the requirements in its own terms, so that what each one changes in a
visit can be told apart from a fault."""
from collections.abc import Mapping, Sequence
from copy import deepcopy
from functools import partial

from sheet_memo import names
from sheet_model import Record, Run, Sheet
from sheet_play import Table
from sheet_words import holds

STORY_ORDER, HUSHED, OUT, LAST_DAY = "EN15", "EN12", "EN19", "EN63"
RULES = (STORY_ORDER, HUSHED, OUT, LAST_DAY)


def last_look(run: Run) -> int:
    """The last day before this one that somebody looked in on."""
    return max((day for day in run.visited if day < int(run.day)), default=0)


def by_dawns(run: Run, scene: str) -> int | None:
    """`sign:` as the game's save of this run has it. The reader counts a day from the time the sign came, and the day after the last look
    from the sign's date, which after an afternoon's sign is a day further on."""
    if scene not in run.at:
        return None
    days = int(run.day - run.at[scene][0])
    return min(days, days - (int(run.day) - last_look(run)) + 1)


class Ruled(Table):
    """Plays the scenes of one visit again and again, each time with one more of RULES."""

    def __init__(self, sheets: list[Sheet], run: Run) -> None:
        super().__init__(sheets, run)
        self.rules, self.played = RULES[:0], list[str]()
        self.jobs: Mapping[str, str] = {}
        self._at = {r["id"]: n for n, s in enumerate(sheets) for kind in ("beats", "states") for r in s[kind]}
        self._ordinary = self.book.ordinary
        self._scenes = {b["id"]: b for s in sheets for b in s["beats"]}
        self._cards = {c["id"]: c for s in sheets for c in s["play"]}

    def by_rules(self, run: Run, jobs: Mapping[str, str]) -> tuple[tuple[str, ...], ...]:
        """What the visit plays with none of the rules, with the first, with the first two, and so on. `jobs` is who is out, and on what."""
        return tuple(self._visit(run, jobs, RULES[:n]) for n in range(len(RULES) + 1))

    def _visit(self, run: Run, jobs: Mapping[str, str], rules: Sequence[str]) -> tuple[str, ...]:
        own = deepcopy(run, {id(run.rules): run.rules, id(run.whens): run.whens})   # the sheets' own, which no play writes to
        self.run, self.jobs, self.rules, self.played, self.page = own, jobs, tuple(rules), list[str](), []
        if LAST_DAY in self.rules:
            self.run.since_sign = partial(by_dawns, self.run)
        self.book.ordinary = [b | {"light": "day"} for b in self._ordinary] if STORY_ORDER in rules else self._ordinary
        self.scenes()
        return tuple(self.played)

    def lands(self, beat: Record) -> bool:
        if OUT in self.rules:
            return super().lands(beat | {"waits_for": []}) and not self._kept_away(beat)
        return super().lands(beat) and not self._kept_away(beat)

    def scene(self, beat: Record) -> None:
        if self._kept_away(beat):
            return
        self.played.append(beat["id"])
        super().scene(beat)

    def _kept_away(self, beat: Record) -> bool:
        return HUSHED in self.rules and self._hushed(beat) or OUT in self.rules and self._out(beat)

    def _hushed(self, beat: Record) -> bool:
        return any(self._at[s["id"]] > self._at[beat["id"]] for s in self.book.states("hushes") if self.run.value("state", s["id"]))

    def _out(self, beat: Record) -> bool:
        where = self.run.value("state", beat["says"]) if "says" in beat else beat["id"]
        speak = {x["who"] for x in self.slot(str(where))} if where is not None else set[str]()
        needed = {*beat.get("waits_for", []), *(p for p in beat["who"] if p in speak or p == "player")}
        needed -= {x["person"] for x in beat.get("leaves_out", []) if x["person"] not in speak and holds(x["when"], self.run)}
        return any(p in needed and not self._works_past(beat, card) for p, card in self.jobs.items())

    def _works_past(self, beat: Record, card: str) -> bool:
        """It lands on that card, or a stage of it still to come `needs` the scene seen."""
        if beat["lands"].partition("@")[0] == f"card:{card}":
            return True
        up = self.run.stages.get(card, 0)
        return any(("seen", beat["id"]) in self._reads(n["until"]) for n in self._cards[card].get("needs", []) if n["stage"] > up)

    def _reads(self, when: str) -> set[tuple[str, str]]:
        """Every name the condition reads, through the rules of the states it reads too."""
        found, todo = set[tuple[str, str]](), list(names(when))
        while todo:
            name = todo.pop()
            if name not in found:
                found.add(name)
                todo += [n for r in (self.run.rules.get(name[1], []) if name[0] == "state" else []) for n in names(r["when"])]
        return found
