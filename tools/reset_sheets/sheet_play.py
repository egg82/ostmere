"""Play the build sheets as a story: one call is one visit, half a day after the last. Prints only what a player would see.

The numbers are the sheets' own paper ones: each visit the camp puts in the stretch's hand-hours on the open cards, in the
order the player gave, and a build waits for its stones. Nothing here can judge pacing or whether the crafting is fun.
"""
from __future__ import annotations

import random
from collections.abc import Iterator

from sheet_model import Record, Run, Sheet, change_of
from sheet_words import holds, picked, spoken

GATHER = 12
"""Items of any raw store one hand-hour brings in (numbers/units.md, the shared scale)."""
SCENES = 3
"""The most waiting scenes one visit plays; a visit after three days away plays one (GA12)."""
CHATTER = 2
"""The most chatter lines shown in one visit."""
AWAY = 3
"""Days away that bring the coming-home scene (GA12)."""
LATEST = ("goal", "return")
"""Slots, with `built:`, that a later stretch takes over from an earlier one as soon as it has a line for them."""
class Table:
    """Every sheet's records for one run, and the page being written for this visit."""

    def __init__(self, sheets: list[Sheet], run: Run) -> None:
        self.run, self.page, self.built = run, list[str](), list[str]()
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

    # ---- the player's side of a visit ----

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

    def send(self, card: str, people: list[str]) -> None:
        who = next(c for c in self.every("play") if c["id"] == card)["who"]
        if isinstance(who, str):
            raise SystemExit(f"{card} is {who}'s")
        party: Record = who
        if len(people) > party["slots"] or not set(people) <= set(party["from"]):
            raise SystemExit(f"{card} takes {party}")
        self.run.sent[card] = people

    def pass_over(self) -> None:
        """A question seen a day ago and gone past again is left (GA2), unless it is one that never is."""
        for offer in self.every("offers"):
            if offer["left"] and self.run.day - self.run.asked.get(offer["id"], self.run.day) >= 1:
                self.settle(offer["id"], "left", offer["left"]["sets"])

    # ---- what the camp gets done ----

    def cards(self) -> list[Record]:
        return [c for c in self.every("play") if not self.run.value("done", c["id"]) and holds(c["when"], self.run)]

    def work(self, order: list[str], hours: float) -> None:
        """Spend the hand-hours down the order. A build puts up one stage a visit at most, which is twelve hours."""
        rank = {c: n for n, c in enumerate(order)}
        for card in sorted((c for c in self.cards() if c["id"] in rank), key=lambda c: rank[c["id"]]):
            if card["stages"] is None:
                if hours >= card["work_hh"]:
                    hours -= card["work_hh"]
                    self.run.stones += card.get("brings", {}).get("stones", 0)
                    self.finish(card, 1)
                continue
            if hours > 0 and not self.stops(card) and self.supplied(card):
                need = self.cost(card) - self.run.effort.get(card["id"], 0.0)
                self.run.effort[card["id"]] = 0.0 if need <= hours else self.cost(card) - need + hours
                hours = max(0.0, hours - need)
                if not self.run.effort[card["id"]]:
                    self.run.owed.pop(card["id"], None)
                    self.finish(card, self.run.stages.get(card["id"], 0) + 1)

    def finish(self, card: Record, stage: int) -> None:
        self.run.stages[card["id"]] = stage
        self.run.mark(card["id"])
        for line in self.slot(f"{card['id']}@{stage}"):
            if line["id"] not in self.run.said:
                self.show(line)
        if self.run.value("done", card["id"]):
            self.built.append(card["id"])
            if not isinstance(card["who"], str):
                party: Record = card["who"]
                self.run.sent.setdefault(card["id"], party["if_empty"])
            if card.get("outcomes"):
                self.outcome(card)

    def outcome(self, card: Record) -> None:
        roll = random.Random(f"{card['id']} {self.run.day}").uniform(0, sum(o["odds"] or 1 for o in card["outcomes"]))
        for o in card["outcomes"]:
            roll -= o["odds"] or 1
            if roll <= 0 or o is card["outcomes"][-1]:
                self.run.put(o["sets"])
                self.say(f"{card['id']}={o['id']}")
                return

    def stops(self, card: Record) -> bool:
        """A build waits at a mark until the scene on it has been seen (GB1)."""
        here = f"card:{card['id']}@{self.run.stages.get(card['id'], 0)}"
        return any(b["lands"] == here and b["id"] not in self.run.seen for b in self.every("beats"))

    @staticmethod
    def cost(card: Record) -> float:
        return card["work_hh"] + sum(card["inputs"].values()) / GATHER

    def supplied(self, card: Record) -> bool:
        """Carry what stones there are to the build's own pile. False while it still waits for more."""
        inputs: dict[str, int] = card["inputs"]
        owed = self.run.owed.get(card["id"], inputs.get("stones", 0))
        self.run.owed[card["id"]] = owed - self.take(owed)
        return self.run.owed[card["id"]] == 0

    def take(self, stones: int) -> int:
        heap = int(str(self.run.states.get("heap") or 0))
        from_heap = min(stones, heap)
        from_home = min(stones - from_heap, self.run.stones)
        self.run.states["heap"] = heap - from_heap
        self.run.stones -= from_home
        return from_heap + from_home

    # ---- the visit ----

    def visit(self, order: list[str], away: int = 0) -> str:
        """One visit: what came of the last answer, what was built, the scenes that were waiting, what is asked and open."""
        run = self.run
        run.day += away or 0.5
        run.states["away"] = away
        if int(run.day) not in run.visited:
            run.visited.append(int(run.day))
        run.at.setdefault("start", (run.day, 0))
        if not away:
            self.pass_over()
        self.nights()
        self.work(order, self.sheets[-1].head["hands_per_visit"] * (2 * away or 1))
        if away >= AWAY:
            self.say("return")
        self.scenes()
        self.talk()
        self.ask()
        self.close()
        return "\n".join(self.page)

    def morning(self) -> bool:
        return self.run.day % 1 == 0

    def nights(self) -> None:
        """What each night takes: Martin's ring of stones, if the player chose it."""
        if self.morning():
            for state in self.every("states"):
                if "nightly" in state and holds(state["nightly"]["when"], self.run):
                    self.run.states[state["id"]] = self.take(state["nightly"]["stones"]) < state["nightly"]["stones"]

    def lands(self, beat: Record) -> bool:
        if beat["id"] in self.run.seen or not holds(beat["when"], self.run):
            return False
        kind, _, card = beat["lands"].partition(":")
        if kind == "card":
            name, _, stage = card.partition("@")
            return bool(self.run.stages.get(name, 0) >= int(stage or self.run.full.get(name) or 1))
        return kind == "visit" or self.morning()

    def scenes(self) -> None:
        """Every scene a card brought, and the first few that were waiting. A scene opened by another waits a visit (GA1)."""
        ready = [b for b in self.every("beats") if self.lands(b)]
        most = 1 if int(str(self.run.states["away"])) >= AWAY else SCENES
        waiting = [b for b in ready if not b["lands"].startswith("card:")][:most]
        order = ("night", "morning", "day", "dusk") if self.morning() else ("morning", "day", "dusk", "night")
        for beat in sorted((b for b in ready if b in waiting or b["lands"].startswith("card:")), key=lambda b: order.index(b["light"])):
            self.page.append(f"\n[{beat['light']}, {beat['where']}]")
            self.say(beat["id"])
            self.run.seen.append(beat["id"])
            self.run.mark(beat["id"])
            self.run.put(beat["sets"])

    def talk(self) -> None:
        for where, most in (("chatter", CHATTER), ("nag", 1), ("journal", None), ("screen", None)):
            for line in [x for x in self.slot(where) if x["id"] not in self.run.said][:most]:
                self.show(line)

    def ask(self) -> None:
        for offer in self.every("offers"):
            if holds(offer["when"], self.run) and self.run.states.get(offer["id"]) is None:
                self.run.asked.setdefault(offer["id"], self.run.day)
                self.run.mark(offer["id"])
        for offer in self.every("offers"):
            change = change_of(offer)
            if offer["id"] in self.run.asked:
                self.question("QUESTION", offer, offer["answers"])
            elif change["answers"] and self.run.value("state", offer["id"]) and holds(change["until"], self.run):
                self.question("CAN STILL CHANGE", offer, change["answers"])

    def question(self, title: str, offer: Record, answers: list[Record]) -> None:
        self.page.append(f"\n{title} {offer['id']}")
        if title == "QUESTION":
            self.page += ["  " + self.words(x) for x in self.slot("card:" + offer["id"])]
        for a in answers:
            if holds(a.get("when", "always"), self.run):
                self.page.append(f"  [{a['id']}] " + " / ".join(self.card_line(i) for i in a["card"]))
            elif "grey" in a:
                self.page.append("  (not now) " + self.card_line(a["grey"]))

    def card_line(self, name: str) -> str:
        """The version that holds now of the line called `name`."""
        line = next(x for x in self.every("lines") if x["id"] == name)
        return next(self.words(x) for x in self.slot(line["in"]) if x["seq"] == line["seq"])

    def close(self) -> None:
        self.page.append("\nGOAL  " + " ".join(self.words(x) for x in self.slot("goal")))
        self.page += [self.words(x) for x in self.slot("card:heap")]
        for card in self.cards():
            label, *rest = self.slot("card:" + card["id"])
            stage, owed = self.run.stages.get(card["id"], 0), self.run.owed.get(card["id"], 0)
            done = f" ({stage} of {card['stages']} done)" if (card["stages"] or 1) > 1 else ""
            takes = ", ".join(f"{n} {item.replace('_', ' ')}" for item, n in card["inputs"].items())
            short = (f" Each stage takes {takes}." if takes else "") + (f" Waiting for {owed} more stones." if owed else "")
            self.page.append(f"CARD  {card['id']}: {self.words(label)}{done}. " + " ".join(self.words(x) for x in rest) + short)
