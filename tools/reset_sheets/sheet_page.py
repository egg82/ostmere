"""What one visit's page says: which lines play now, with their blanks filled."""
from __future__ import annotations

from collections.abc import Iterator

from sheet_model import Record, Run, Sheet
from sheet_words import holds, picked, spoken

LATEST = ("goal", "return")
"""Slots, with `built:`, that a later stretch takes over from an earlier one as soon as it has a line for them."""


class Page:
    """Every sheet's records for one run, and the page being written for this visit."""

    def __init__(self, sheets: list[Sheet], run: Run) -> None:
        self.run = run
        self.page: list[str] = []
        self.built: list[str] = []
        run.add(sheets)
        self.sheets = [s for s in sheets if s is sheets[0] or holds(s.head["opens"], run)]

    def every(self, kind: str) -> Iterator[Record]:
        for sheet in self.sheets:
            yield from sheet[kind]

    def slot(self, where: str) -> list[Record]:
        if where in LATEST or where.startswith("built:"):
            mine = ([x for x in s["lines"] if x["in"] == where] for s in reversed(self.sheets))
            return picked(next((x for x in mine if x), list[Record]()), self.run)
        return picked((x for x in self.every("lines") if x["in"] == where), self.run)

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
            return str(next(c for c in self.every("play") if c["id"] == card)["inputs"][item])
        if kind == "cost":
            offer, answer, item = name.split(".")
            answers = next(o for o in self.every("offers") if o["id"] == offer)["answers"]
            return str(next(a for a in answers if a["id"] == answer)["cost"][item])
        if source == "built":
            return " ".join(self.words(x) for c in self.built for x in self.slot(f"built:{c}"))
        return str(self.run.value("state", source))

    def show(self, line: Record) -> None:
        self.run.said.append(line["id"])
        self.run.put(line.get("sets", {}))
        who, text = line["who"], self.words(line)
        if not text:
            return
        self.page.append({"telling": text, "journal": f"(Your journal) {text}"}.get(who, f'{who.capitalize()}: "{text}"'))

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
            out = f" Up to {party['slots']} can go, from: {', '.join(party['from'])}."
        outcomes: list[Record] = card.get("outcomes", [])
        if not outcomes:
            return out
        if not holds(card.get("odds_known", "always"), self.run):
            return out + " Nobody knows the odds."
        whole = sum(o["odds"] for o in outcomes)
        return out + " Odds: " + ", ".join(f"{o['id'].replace('_', ' ')} {round(100 * o['odds'] / whole)}%" for o in outcomes) + "."
