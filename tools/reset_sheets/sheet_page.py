"""What one visit's page says: which lines play now, with their blanks filled."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator

from sheet_model import Record, Run, Sheet
from sheet_words import holds, picked, spoken

WAITING = 3
"""The `seq` of the coming-home scene that says what is waiting."""


class Page:
    """Every sheet's records for one run, and the page being written for this visit."""

    def __init__(self, sheets: list[Sheet], run: Run) -> None:
        self.run = run
        self.page: list[str] = []
        self.built: list[str] = []
        run.add(sheets)
        self.sheets = [s for s in sheets if s is sheets[0] or holds(s.head["opens"], run)]
        self.lines = defaultdict[str, list[Record]](list)
        for line in self.every("lines"):
            self.lines[line["in"]].append(line)

    def every(self, kind: str) -> Iterator[Record]:
        for sheet in self.sheets:
            yield from sheet[kind]

    def slot(self, where: str) -> list[Record]:
        if where == "return":
            return self.coming_home()
        if where == "goal" or where.startswith("built:"):
            mine = ([x for x in s["lines"] if x["in"] == where] for s in reversed(self.sheets))
            return picked(next((x for x in mine if x), list[Record]()), self.run)
        return picked(self.lines[where] if where in self.lines else [], self.run)

    def coming_home(self) -> list[Record]:
        """The coming-home scene. A later stretch takes over only the `seq` it has lines for, so the openers carry on."""
        latest: dict[int, list[Record]] = {}
        for sheet in self.sheets:
            mine = [x for x in sheet["lines"] if x["in"] == "return"]
            latest |= {n: [x for x in mine if x["seq"] == n] for n in {x["seq"] for x in mine}}
        if self.hushed():
            latest = {n: lines for n, lines in latest.items() if n == WAITING}
        return picked((x for lines in latest.values() for x in lines), self.run)

    def hushed(self) -> bool:
        """The player is somewhere the town's daily talk can't reach: a state that `hushes` holds."""
        return any(s.get("hushes") and self.run.value("state", s["id"]) for s in self.every("states"))

    def able(self, party: Record) -> list[str]:
        """Who a job can take now: everybody in `from` but those it leaves out while their `when` holds."""
        out = {x["person"] for x in party.get("leaves_out", []) if holds(x["when"], self.run)}
        return [p for p in party["from"] if p not in out]

    def inputs(self, card: Record) -> dict[str, int]:
        """What a stage takes now: one set of items, or the first of a list whose `when` holds."""
        inputs: dict[str, int] | list[Record] = card["inputs"]
        return next(i["inputs"] for i in inputs if holds(i["when"], self.run)) if isinstance(inputs, list) else inputs

    def odds(self, outcome: Record) -> float:
        """An outcome's odds now: one number, or the first of a list whose `when` holds."""
        odds: float | list[Record] = outcome["odds"]
        return next(o["odds"] for o in odds if holds(o["when"], self.run)) if isinstance(odds, list) else odds

    def can_happen(self, card: Record) -> list[Record]:
        return [o for o in card.get("outcomes", []) if holds(o.get("when", "always"), self.run)]

    def words(self, line: Record) -> str:
        text = line["text"]
        for blank, source in line.get("fills", {}).items():
            value = self.filled(source)
            if line["who"] not in ("telling", "journal") and value.isdigit():
                value = spoken(int(value))
            text = text.replace("{" + blank + "}", value)
        return text[:1].upper() + text[1:]

    def filled(self, source: str | Record) -> str:
        if isinstance(source, dict):
            return source["example"]
        kind, _, name = source.partition(":")
        if kind == "stage":
            return str(self.run.stages.get(name, 0))
        if kind == "input":
            card, _, item = name.partition(".")
            return str(self.inputs(next(c for c in self.every("play") if c["id"] == card))[item])
        if kind == "cost":
            offer, answer, item = name.split(".")
            answers = next(o for o in self.every("offers") if o["id"] == offer)["answers"]
            cost: Record | list[Record] = next(a for a in answers if a["id"] == answer)["cost"]
            return str((next(c["cost"] for c in cost if holds(c["when"], self.run)) if isinstance(cost, list) else cost)[item])
        if source == "built":
            return " ".join(self.words(x) for c in self.built for x in self.slot(f"built:{c}"))
        return str(self.run.value("state", source))

    def show(self, line: Record) -> None:
        self.run.said.append(line["id"])
        self.run.put(line.get("sets", {}))
        who, text = line["who"], self.words(line)
        if not text:
            return
        self.page.append({"telling": text, "journal": f"(Your journal) {text}"}.get(who, f'{self.name(who)}: "{text}"'))

    def name(self, who: str) -> str:
        """What a speaker is called on screen: the person's `name`, for somebody who never gives one."""
        return next((p["name"] for p in self.every("people") if p["person"] == who and "name" in p and holds(p["when"], self.run)), who.capitalize())

    def say(self, where: str) -> None:
        for line in self.slot(where):
            self.show(line)

    def card_line(self, name: str) -> str:
        """The version that holds now of the line called `name`."""
        line = next(x for x in self.every("lines") if x["id"] == name)
        return next(self.words(x) for x in self.slot(line["in"]) if x["seq"] == line["seq"])

    def risk(self, card: Record) -> str:
        """Who can go on a job, and its odds if anybody in town could know them."""
        out = ""
        if not isinstance(card["who"], str):
            party: Record = card["who"]
            least = f"{party['least']} to " if party.get("least", 1) > 1 else "Up to "
            out = f" {least}{party['slots']} can go, from: {', '.join(self.able(party))}."
        outcomes = self.can_happen(card)
        if not outcomes:
            return out
        if not holds(card.get("odds_known", "always"), self.run):
            return out + " Nobody knows the odds."
        whole = sum(self.odds(o) for o in outcomes)
        return out + " Odds: " + ", ".join(f"{o['id'].replace('_', ' ')} {round(100 * self.odds(o) / whole)}%" for o in outcomes) + "."
