"""Play the build sheets as a story: one call is one visit, half a day after the last. Prints only what a player would see.

The numbers are the sheets' own paper ones: each visit the camp puts in the stretch's hand-hours on the open cards, in the
order the player gave, and a build waits for its stones. Nothing here can judge pacing or whether the crafting is fun.
"""
from __future__ import annotations

import random

from sheet_model import Record, change_of, story_order
from sheet_page import Page
from sheet_words import holds

GATHER = 12
"""Items of any raw store one hand-hour brings in (numbers/units.md, the shared scale)."""
SCENES = 3
"""The most waiting scenes one visit plays; a visit after three days away plays one (GA12)."""
CHATTER = 2
"""The most chatter lines shown in one visit."""
AWAY = 3
"""Days away that bring the coming-home scene (GA12)."""


class Table(Page):
    """One run, and what the player and the camp do to it in a visit."""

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
        able = self.able(party)
        if not party.get("least", 1) <= len(people) <= self.places(party) or not set(people) <= set(able):
            raise SystemExit(f"{card} takes {party.get('least', 1)} to {self.places(party)} of {', '.join(able)}")
        self.run.sent[card] = people

    def pass_over(self, away: int) -> None:
        """A question seen a day ago and gone past again is left (GA2), unless it is one that never is.

        Being away leaves nothing. A `soon` question is left at the next visit, however long that is.
        Going past a second asking changes nothing: the first answer stands."""
        for offer in self.every("offers"):
            since = self.run.day - self.run.asked.get(offer["id"], self.run.day)
            soon = bool(since and offer["left"] and offer["left"].get("soon"))
            if not soon and (away or since < 1):
                continue
            if offer["id"] in self.run.again:
                self.run.asked.pop(offer["id"])
            elif offer["left"]:
                self.settle(offer["id"], "left", offer["left"]["sets"])

    # ---- what the camp gets done ----

    def cards(self) -> list[Record]:
        return [c for c in self.every("play") if not self.run.value("done", c["id"]) and holds(c["when"], self.run)]

    def work(self, order: list[str], hours: float) -> None:
        """Spend the hand-hours down the order. A build puts up one stage a visit at most, which is twelve hours.

        Whoever was sent on a job has gone, so those jobs come first, named in the order or not."""
        rank = {c: n for n, c in enumerate([*self.run.sent, *(c for c in order if c not in self.run.sent)])}
        for card in sorted((c for c in self.cards() if c["id"] in rank), key=lambda c: rank[c["id"]]):
            if self.waits(card):
                continue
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

    def waits(self, card: Record) -> bool:
        """Nobody goes on this job until the player sends somebody, for as long as its `waits` holds."""
        party: Record = {} if isinstance(card["who"], str) else card["who"]
        return "waits" in party and card["id"] not in self.run.sent and holds(party["waits"], self.run)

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
                self.run.sent.setdefault(card["id"], [p for p in party["if_empty"] if p in self.able(party)][:self.places(party)])
            if card.get("outcomes"):
                self.outcome(card)
        if card["stages"] is None or self.run.value("done", card["id"]):
            for mark in card.get("marks", []):
                if holds(mark["when"], self.run):
                    self.run.put(mark["sets"])

    def outcome(self, card: Record) -> None:
        can = self.can_happen(card)
        roll = random.Random(f"{card['id']} {self.run.day}").uniform(0, sum(self.odds(o) for o in can))
        for o in can:
            roll -= self.odds(o)
            if roll <= 0 or o is can[-1]:
                self.run.put(o["sets"])
                self.say(f"{card['id']}={o['id']}")
                return

    def stops(self, card: Record) -> bool:
        """A build waits at a mark until the scene on it has been seen (GB1), and for what its next stage `needs`."""
        here = f"card:{card['id']}@{self.run.stages.get(card['id'], 0)}"
        return self.needs(card) or any(b["lands"] == here and b["id"] not in self.run.seen for b in self.every("beats"))

    def needs(self, card: Record) -> bool:
        """The card's next stage can't start yet, because its `until` doesn't hold."""
        following = self.run.stages.get(card["id"], 0) + 1
        return any(n["stage"] == following and not holds(n["until"], self.run) for n in card.get("needs", []))

    def cost(self, card: Record) -> float:
        return card["work_hh"] + sum(self.inputs(card).values()) / GATHER

    def supplied(self, card: Record) -> bool:
        """Carry what stones there are to the build's own pile. False while it still waits for more."""
        owed = self.run.owed.get(card["id"], self.inputs(card).get("stones", 0))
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
        self.pass_over(away)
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
            for card in beat.get("reopens", []):
                if holds(card["when"], self.run):
                    self.run.stages[card["card"]] = 0
                    self.run.sent.pop(card["card"], None)

    def talk(self) -> None:
        if self.hushed():
            return
        act = max(story_order(s.id)[0] for s in self.sheets if holds(s.head["opens"], self.run))
        mine = {x["id"]: n for n, s in enumerate(self.sheets) if story_order(s.id)[0] == act for x in s["lines"] if x["in"] == "chatter"}
        for where, most in (("chatter", CHATTER), ("nag", 1), ("journal", None), ("screen", None)):
            fresh = [x for x in self.slot(where) if x["id"] not in self.run.said]
            if where == "chatter":
                fresh = sorted((x for x in fresh if x["id"] in mine), key=lambda x: -mine[x["id"]])
            for line in fresh[:most]:
                self.show(line)

    def ask(self) -> None:
        for offer in self.every("offers"):
            if not offer["left"] and offer["id"] not in self.run.again and not holds(offer["when"], self.run):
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

    def asks_again(self, offer: Record) -> bool:
        """An answered question comes back once, when its `again` holds."""
        name = offer["id"]
        return "again" in offer and name not in self.run.asked and name not in self.run.again and holds(offer["again"], self.run)

    def question(self, title: str, offer: Record, answers: list[Record]) -> None:
        self.page.append(f"\n{title} {offer['id']}")
        if title == "QUESTION":
            self.page += ["  " + self.words(x) for x in self.slot("card:" + offer["id"])]
        else:
            self.page += [f"  Now: {self.card_line(a['card'][0])}" for a in self.standing(offer)]
        for a in answers:
            if holds(a.get("when", "always"), self.run):
                self.page.append(f"  [{a['id']}] " + " / ".join(self.card_line(i) for i in a["card"]))
            elif grey := self.grey(a):
                self.page.append("  (not now) " + self.card_line(grey))

    def grey(self, answer: Record) -> str | None:
        """The line shown in place of an answer that can't be picked: one, or the first of a list whose `when` holds."""
        grey: str | list[Record] | None = answer.get("grey")
        return next((g["line"] for g in grey if holds(g["when"], self.run)), None) if isinstance(grey, list) else grey

    def close(self) -> None:
        self.page.append("\nGOAL  " + " ".join(self.words(x) for x in self.slot("goal")))
        self.page += [self.words(x) for x in self.slot("card:heap")]
        for card in self.cards():
            label, *rest = self.slot("card:" + card["id"])
            stage, owed = self.run.stages.get(card["id"], 0), self.run.owed.get(card["id"], 0)
            done = f" ({stage} of {card['stages']} done)" if (card["stages"] or 1) > 1 else ""
            takes = ", ".join(f"{n} {item.replace('_', ' ')}" for item, n in self.inputs(card).items())
            short = (f" Each stage takes {takes}." if takes else "") + (f" Waiting for {owed} more stones." if owed else "")
            short += " The next stage can't start yet." if self.needs(card) else ""
            says = " ".join(self.words(x) for x in rest) + short + self.risk(card)
            self.page.append(f"CARD  {card['id']}: {self.words(label)}{done}. {says}")
