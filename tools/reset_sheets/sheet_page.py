"""What one visit's page says: which lines play now, with their blanks filled."""
from __future__ import annotations

from collections.abc import Collection
from itertools import combinations

from sheet_book import Book
from sheet_model import Record, Run, Sheet, closed, value_cases
from sheet_words import holds, picked, spoken


class Page:
    """Every sheet's records for one run, and the page being written for this visit."""

    def __init__(self, sheets: list[Sheet], run: Run) -> None:
        self.run = run
        run.add(sheets)
        self.written = closed(sheets)
        self.sheets: list[Sheet] = []
        self.fresh()

    def fresh(self) -> None:
        """An empty page for the next visit, with the records of every stretch that is open now."""
        self.page: list[str] = []
        self.built: list[str] = []
        now = [s for s in self.written if s is self.written[0] or holds(s.head["opens"], self.run)]
        if now != self.sheets:
            self.sheets, self.book = now, Book(now)

    def every(self, kind: str) -> list[Record]:
        return self.book.records[kind]

    def slot(self, where: str) -> list[Record]:
        return picked(self.book.waiting if where == "return" and self.hushed() else self.book.slots.get(where, []), self.run)

    def unsaid(self, where: str) -> list[Record]:
        """The lines of a slot that speaks each of its lines once, whichever version it was. One with no words and nothing to set says nothing yet."""
        said = self.run.said
        left = [versions for versions in self.book.slots.get(where, []) if not any(x["id"] in said for x in versions)]
        return [x for x in picked(left, self.run) if x["text"] or x.get("sets")]

    def hushed(self) -> bool:
        """The player is somewhere the town's daily talk can't reach: a state that `hushes` holds."""
        return any(self.run.value("state", s["id"]) for s in self.book.states("hushes"))

    def able(self, party: Record) -> list[str]:
        """Who a job can take now: everybody in `from` but those it leaves out while their `when` holds."""
        out = {x["person"] for x in party.get("leaves_out", []) if holds(x["when"], self.run)}
        return [p for p in party["from"] if p not in out]

    def places(self, party: Record) -> int:
        """How many can go on a job now: one number, or the first of a list whose `when` holds."""
        slots: int | list[Record] = party["slots"]
        return next(s["slots"] for s in slots if holds(s["when"], self.run)) if isinstance(slots, list) else slots

    def enough(self, party: Record, who: Collection[str]) -> bool:
        """As many as `least`, or one person who may go `alone`."""
        return len(who) >= party.get("least", 1) or len(who) == 1 and next(iter(who)) in party.get("alone", [])

    def values(self, setting: Record) -> list[str | int]:
        """What a card's setting can be now: one list, or the first of those whose `when` holds."""
        cases = value_cases(setting)
        return next(c["values"] for c in cases if holds(c["when"], self.run))

    def inputs(self, card: Record) -> dict[str, int]:
        """What a stage takes now: one set of items, or the first of a list whose `when` holds."""
        inputs: dict[str, int] | list[Record] = card["inputs"]
        return next(i["inputs"] for i in inputs if holds(i["when"], self.run)) if isinstance(inputs, list) else inputs

    def work_hh(self, card: Record) -> float:
        """The hand-hours a card's next stage takes: one number, or the first of a list whose `when` holds."""
        hours: float | list[Record] = card["work_hh"]
        return next(h["work_hh"] for h in hours if holds(h["when"], self.run)) if isinstance(hours, list) else hours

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
            if line["who"] != "telling" and value.isdigit():
                value = spoken(int(value))
            text = text.replace("{" + blank + "}", value)
        return text[:1].upper() + text[1:]

    def filled(self, source: str | Record) -> str:
        if isinstance(source, dict):
            return spoken(int(str(self.run.states["away"]))) if source["from"] == "away" else source["example"]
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
        """What a speaker is called on screen: the latest stretch's `name` for them, which somebody has until they give their own."""
        return next((p["name"] for p in self.book.called.get(who, []) if holds(p["when"], self.run)), who.capitalize())

    def say(self, where: str) -> None:
        for line in self.slot(where):
            self.show(line)

    def grey(self, answer: Record) -> str | None:
        """The line shown in place of an answer that can't be picked: one, or the first of a list whose `when` holds."""
        grey: str | list[Record] | None = answer.get("grey")
        return next((g["line"] for g in grey if holds(g["when"], self.run)), None) if isinstance(grey, list) else grey

    def card_line(self, name: str) -> str:
        """The version that holds now of the line called `name`."""
        line = self.book.named[name]
        return next(self.words(x) for x in self.slot(line["in"]) if x["seq"] == line["seq"])

    def risk(self, card: Record) -> str:
        """Who can go on a job, and its odds if anybody in town could know them."""
        out = ""
        if not isinstance(card["who"], str):
            party: Record = card["who"]
            least = f"{party['least']} to " if party.get("least", 1) > 1 else "Up to "
            out = f" {least}{self.places(party)} can go, from: {', '.join(self.able(party))}."
        if not card.get("outcomes"):
            return out
        if not holds(card.get("odds_known", "always"), self.run):
            return out + " Nobody knows the odds."
        parties = {who: self.chances(card, who) for who in self.parties(card)}
        told = list(dict.fromkeys(parties.values()))
        if len(told) < 2:
            return out + "".join(f" Odds: {x}." for x in told)
        return out + " Odds: " + "; ".join(f"{_company([w for w in parties if parties[w] == x], list(parties))}: {x}" for x in told) + "."

    def parties(self, card: Record) -> list[tuple[str, ...]]:
        """Everybody who could go together on a job: the party already sent, or every one the player could send."""
        if isinstance(card["who"], str) or card["id"] in self.run.sent:
            return [tuple(self.run.sent.get(card["id"], []))]
        party: Record = card["who"]
        able = self.able(party)
        return [who for n in range(self.places(party) + 1) for who in combinations(able, n) if self.enough(party, who)]

    def chances(self, card: Record, who: tuple[str, ...]) -> str:
        """The odds if these people go. An outcome can hang on who went, so they are worked out with the party sent."""
        before = dict(self.run.sent)
        if who:
            self.run.sent[card["id"]] = list(who)
        outcomes = self.can_happen(card)
        whole = sum(self.odds(o) for o in outcomes)
        said = ", ".join(f"{o['id'].replace('_', ' ')} {round(100 * self.odds(o) / whole)}%" for o in outcomes)
        self.run.sent = before
        return said


def _company(mine: list[tuple[str, ...]], every: list[tuple[str, ...]]) -> str:
    """The plainest words for which parties these are: how many go, whether the player does, or their names."""
    sizes = {len(w) for w in mine}
    if len({len(w) for w in every}) > 1 and {w for w in every if len(w) in sizes} == set(mine):
        return " or ".join(map(str, sorted(sizes))) + " going"
    if max(map(len, every)) > 1 and len({"player" in w for w in every}) > 1:
        for goes, words in ((True, "with you"), (False, "without you")):
            if {w for w in every if ("player" in w) == goes} == set(mine):
                return words
    return ", ".join(" and ".join("You" if p == "player" else p.capitalize() for p in w) for w in mine)
