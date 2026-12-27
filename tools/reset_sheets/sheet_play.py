"""Play the build sheets as a story: one call is one visit, half a day after the last. Prints only what a player would see.

The numbers are the sheets' own paper ones: each visit the camp puts in the stretch's hand-hours on the open cards, in the
order the player gave, and a build waits for its stones. Nothing here can judge pacing or whether the crafting is fun.
"""
from __future__ import annotations

import math
import random

from sheet_ask import Questions
from sheet_model import Record, story_order
from sheet_words import holds

GATHER = 12
"""Items of any raw store one hand-hour brings in (numbers/units.md, the shared scale)."""
TURN = 6
"""Hand-hours one visit puts into a job without a round that makes stones out of nothing that runs out, such as the stream."""
SCENES = 3
"""The most waiting scenes one visit plays, besides those a card brought."""
CHATTER = 2
"""The most chatter lines shown in one visit; it leaves one of those ready for the next visit, but one without a scene always says one."""
AWAY = 3
"""Days away that bring the coming-home scene (GA12)."""


class Table(Questions):
    """One run, and what the player and the camp do to it in a visit."""

    # ---- the player's side of a visit ----

    def send(self, card: str, people: list[str]) -> None:
        who = next(c for c in self.every("play") if c["id"] == card)["who"]
        if isinstance(who, str):
            raise SystemExit(f"{card} is {who}'s")
        party: Record = who
        able = self.able(party)
        if not self.enough(party, people) or len(people) > self.places(party) or not set(people) <= set(able):
            raise SystemExit(f"{card} takes {party.get('least', 1)} to {self.places(party)} of {', '.join(able)}")
        self.run.sent[card] = people

    # ---- what the camp gets done ----

    def cards(self) -> list[Record]:
        is_open = [c for c in self.every("play") if not self.run.value("done", c["id"]) and holds(c["when"], self.run)]
        taken = [old for c in is_open for old in self.takes_over(c)]
        return [c for c in is_open if c["id"] not in taken] if taken else is_open

    def takes_over(self, card: Record) -> list[str]:
        """The older cards this one closes where they stand. Whoever was on them goes on with this one."""
        return [t["card"] for t in card.get("takes_over", []) if holds(t["when"], self.run)]

    def work(self, order: list[str], hours: float) -> None:
        """Spend the hand-hours down the order. A build puts up one stage a visit at most, which is twelve hours.

        Whoever was sent on a job has gone, so those jobs come first, named in the order or not."""
        rank = {c: n for n, c in enumerate([*self.run.sent, *(c for c in order if c not in self.run.sent)])}
        for card in sorted((c for c in self.cards() if c["id"] in rank), key=lambda c: rank[c["id"]]):
            for old in self.takes_over(card):
                self.run.sent.setdefault(card["id"], self.run.sent.get(old, []))
            if "lands" in card or self.waits(card):
                continue
            if card["stages"] is None:
                made = 0 if "out_of" in card or self.work_hh(card) else sum(m["amount"] for m in card.get("makes", []) if m["what"] == "stones")
                spent = TURN if made else self.work_hh(card)
                if hours >= spent:
                    hours -= spent
                    self.run.stones += card.get("brings", {}).get("stones", 0) + made * TURN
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
                self.run.sent.setdefault(card["id"], self.town_sends(party))
            if card.get("outcomes"):
                self.outcome(card)
        if card["stages"] is None or self.run.value("done", card["id"]):
            for mark in card.get("marks", []):
                if holds(mark["when"], self.run):
                    self.run.put(mark["sets"])

    def town_sends(self, party: Record) -> list[str]:
        """Who goes when the player sends nobody. A place left over goes to somebody with no name from the crew `fill` names."""
        named, places = [p for p in party["if_empty"] if p in self.able(party)], self.places(party)
        return [*named, *([f"{party['fill']} hand"] * places if "fill" in party else [])][:places]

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
        return self.needs(card) or any(b["id"] not in self.run.seen for b in self.book.landing.get(here, []))

    def needs(self, card: Record) -> bool:
        """The card's next stage can't start yet, because its `until` doesn't hold."""
        following = self.run.stages.get(card["id"], 0) + 1
        return any(n["stage"] == following and not holds(n["until"], self.run) for n in card.get("needs", []))

    def cost(self, card: Record) -> float:
        return self.work_hh(card) + sum(self.inputs(card).values()) / GATHER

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
        run.day = math.ceil(run.day + away) if away else run.day + 0.5
        run.states["just_back"] = away >= AWAY > int(str(run.states["away"]))
        run.states["away"] = away
        if int(run.day) not in run.visited:
            run.visited.append(int(run.day))
        run.at.setdefault("start", (run.day, 0))
        run.settle()
        self.pass_over()
        self.nights()
        self.dawn()
        self.work(order, self.sheets[-1].head["hands_per_visit"] * (2 * away or 1))
        if away >= AWAY:
            self.say("return")
        told = len(self.run.seen)
        self.scenes()
        self.talk(quiet=len(self.run.seen) == told)
        self.ask()
        self.close()
        return "\n".join(self.page)

    def morning(self) -> bool:
        return self.run.day % 1 == 0

    def nights(self) -> None:
        """What each night takes: Martin's ring of stones, if the player chose it."""
        if self.morning():
            for state in self.book.states("nightly"):
                if holds(state["nightly"]["when"], self.run):
                    self.run.states[state["id"]] = self.take(state["nightly"]["stones"]) < state["nightly"]["stones"]

    def dawn(self) -> None:
        """Do each card that `lands` as the first visit after a night opens."""
        if self.morning():
            for card in [c for c in self.cards() if c.get("lands") == "light"]:
                self.finish(card, 1)

    def lands(self, beat: Record) -> bool:
        if beat["id"] in self.run.seen and not beat.get("repeats") or not holds(beat["when"], self.run):
            return False
        if beat.get("waits_for") and self.out() & set(beat["waits_for"]):
            return False
        kind, _, card = beat["lands"].partition(":")
        if kind == "card":
            name, _, stage = card.partition("@")
            return bool(self.run.stages.get(name, 0) >= int(stage or self.run.full.get(name) or 1))
        return kind == "visit" or self.morning()

    def out(self) -> set[str]:
        """Everybody who was sent on a job that isn't finished."""
        return {p for c in self.cards() if self.run.stages.get(c["id"], 0) < (c["stages"] or 1) for p in self.run.sent.get(c["id"], [])}

    def scenes(self) -> None:
        """Every scene a card brought, and the first few that were waiting; just back from days away, only one of them all, a card's first (GA12).
        A scene opened by another waits a visit (GA1), unless it is `at_once`: those play after the rest, each looked for again
        once the one before it has played. One whose `when` an earlier scene of the visit has ended doesn't play."""
        ready = [b for b in self.book.ordinary if self.lands(b)]
        brought = [b["id"] for b in ready if b["lands"].startswith("card:")]
        waiting = [b["id"] for b in ready if b["id"] not in brought][:SCENES]
        plays = [*brought, *waiting][:1 if self.run.states["just_back"] else None]
        order = ("night", "morning", "day", "dusk") if self.morning() else ("morning", "day", "dusk", "night")
        for beat in sorted((b for b in ready if b["id"] in plays), key=lambda b: order.index(b["light"])):
            if holds(beat["when"], self.run):
                self.scene(beat)
        while opened := next((b for b in self.book.at_once if self.lands(b)), None):
            self.scene(opened)

    def scene(self, beat: Record) -> None:
        self.page.append(f"\n[{beat['light']}, {beat['where']}]")
        for cleared in [c for c in beat.get("clears", []) if holds(c["when"], self.run)]:
            self.run.forget(cleared["states"], cleared["scene"])
        where = self.run.value("state", beat["says"]) if "says" in beat else beat["id"]
        if where is not None:
            self.say(str(where))
        self.run.seen.append(beat["id"])
        self.run.mark(beat["id"])
        self.run.put(beat["sets"])
        for card in beat.get("reopens", []):
            if holds(card["when"], self.run):
                self.run.stages[card["card"]] = 0
                self.run.sent.pop(card["card"], None)
                self.run.effort.pop(card["card"], None)

    def talk(self, quiet: bool) -> None:
        if self.hushed():
            return
        act = max(story_order(s.id)[0] for s in self.sheets if holds(s.head["opens"], self.run))
        mine = self.book.chatter(act)
        for where, most in (("chatter", CHATTER), ("nag", 1), ("journal", None), ("screen", None)):
            fresh = self.unsaid(where)
            if where == "chatter":
                fresh = sorted((x for x in fresh if x["id"] in mine), key=lambda x: -mine[x["id"]])
                most = max(int(quiet), min(CHATTER, len(fresh) - 1))
            for line in fresh[:most]:
                self.show(line)

    def known(self) -> None:
        """What has come to somebody's page in the Book since the last visit."""
        for where in (w for w in self.book.slots if w.startswith(("person:", "long_work:"))):
            for line in self.slot(where):
                if line["id"] not in self.run.said:
                    self.show(line)

    def close(self) -> None:
        self.known()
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
