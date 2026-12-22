"""The questions of a visit: what is asked, answered, changed, and left by somebody who goes past it."""
from __future__ import annotations

from sheet_model import Record, change_of, greys_of
from sheet_page import Page
from sheet_words import holds


class Questions(Page):
    """One run, and the questions on its screen."""

    def answer(self, offer: str, answer: str) -> None:
        """Answer an open question, or change an answer while it can still be changed (GB12)."""
        record = next((o for o in self.every("offers") if o["id"] == offer), None)
        if record and offer in self.run.asked:
            choices, mark = record["answers"], "="
        elif record and self.run.value("state", offer) and holds(change_of(record)["until"], self.run):
            choices, mark = change_of(record)["answers"], ">"
        else:
            raise SystemExit(f"{offer} isn't being asked. Open: {sorted(self.run.asked) or 'nothing'}")
        open_now: dict[str, Record] = {a["id"]: a for a in choices if holds(a.get("when", "always"), self.run)}
        if answer not in open_now:
            raise SystemExit(f"{offer} takes {sorted(open_now)}")
        self.settle(offer, answer, open_now[answer]["sets"], mark)

    def settle(self, offer: str, answer: str, sets: Record, mark: str = "=") -> None:
        self.run.asked.pop(offer, None)
        self.run.put(sets)
        for line in self.slot(f"{offer}{mark}{answer}"):
            if mark == "=" or line["id"] not in self.run.said:
                self.show(line)

    def pass_over(self) -> None:
        """A question seen a day ago and gone past again is left (GA2), unless it is one that never is.

        Being `just_back` from days away leaves nothing, and neither does a question that has gone off the screen. A `soon` question is left at the next visit, however long that is.
        Going past a second asking changes nothing: the first answer stands."""
        for offer in self.every("offers"):
            if offer["id"] not in self.run.asked or offer["id"] not in self.run.again and not self.still_stands(offer):
                continue
            since = self.run.day - self.run.asked[offer["id"]]
            soon = bool(since and offer["left"] and offer["left"].get("soon"))
            if not soon and (self.run.states["just_back"] or since < 1):
                continue
            if offer["id"] in self.run.again:
                self.run.asked.pop(offer["id"])
            elif offer["left"]:
                self.settle(offer["id"], "left", offer["left"]["sets"])

    def ask(self) -> None:
        for offer in self.every("offers"):
            if offer["id"] in self.run.asked and offer["id"] not in self.run.again and not self.still_stands(offer):
                self.run.asked.pop(offer["id"], None)
            if self.run.states.get(offer["id"]) is not None and offer["id"] not in self.run.again:
                self.run.asked.pop(offer["id"], None)
            if holds(offer["when"], self.run) and self.run.states.get(offer["id"]) is None:
                self.run.asked.setdefault(offer["id"], self.run.day)
                self.run.mark(offer["id"])
            elif self.asks_again(offer):
                self.run.again.append(offer["id"])
                self.run.asked[offer["id"]] = self.run.day
        same: list[str] = []
        for offer in self.every("offers"):
            change = change_of(offer)
            if offer["id"] in self.run.asked:
                self.question("QUESTION", offer, offer["answers"])
            elif change["answers"] and self.run.value("state", offer["id"]) and holds(change["until"], self.run):
                able = [a["id"] for a in change["answers"] if holds(a.get("when", "always"), self.run)]
                if self.run.changeable.get(offer["id"]) == able:
                    same.append(offer["id"])
                else:
                    self.run.changeable[offer["id"]] = able
                    self.question("CAN STILL CHANGE", offer, change["answers"])
        if same:
            self.page.append(f"\nCan still be changed, as before: {', '.join(same)}")

    def standing(self, offer: Record) -> list[Record]:
        """The answer that holds now, if one gives exactly what is so: one this player could pick, before one they couldn't."""
        barred = {a["id"] for a in offer["answers"] if not holds(a.get("when", "always"), self.run)}
        both = [*change_of(offer)["answers"], *offer["answers"]]
        for a in sorted(both, key=lambda a: a["id"] in barred):
            now = {k: v for k, v in a["sets"].items() if k != offer["id"] and v is not True}
            if now and all(self.run.value("state", k) == v for k, v in now.items()):
                return [a]
        return []

    def still_stands(self, offer: Record) -> bool:
        """A question on screen goes when its `when` stops holding, but not because another one has opened: `open:` is read as no."""
        asked, self.run.asked = self.run.asked, {}
        stands = holds(offer["when"], self.run)
        self.run.asked = asked
        return stands

    def asks_again(self, offer: Record) -> bool:
        """An answered question comes back once, when its `again` holds."""
        name = offer["id"]
        return "again" in offer and name not in self.run.asked and name not in self.run.again and holds(offer["again"], self.run)

    def hidden_card(self, answer: Record) -> list[str]:
        """The button and text of an answer that can't be picked and has no grey line to say why: it isn't on screen at all."""
        shown = holds(answer.get("when", "always"), self.run) or self.grey(answer)
        return [] if shown else answer["card"]

    def question(self, title: str, offer: Record, answers: list[Record]) -> None:
        self.page.append(f"\n{title} {offer['id']}")
        if title == "QUESTION":
            unseen = {self.book.named[i]["seq"] for a in offer["answers"] for i in [*greys_of(a, "line"), *self.hidden_card(a)]}
            self.page += ["  " + self.words(x) for x in self.slot("card:" + offer["id"]) if x["seq"] not in unseen]
        else:
            self.page += [f"  Now: {self.card_line(a['card'][0])}" for a in self.standing(offer)]
        for a in answers:
            if holds(a.get("when", "always"), self.run):
                self.page.append(f"  [{a['id']}] " + " / ".join(self.card_line(i) for i in a["card"]))
            elif grey := self.grey(a):
                self.page.append("  (not now) " + self.card_line(grey))
