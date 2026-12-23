"""Plays the `act` rows of a recording on the new engine, through the game's own actions at the recorded seconds, and lists what came
of them, each with its second.

On main a tap takes all of the player's hands until its bar is full, and then the mix goes on. Here a tap only starts the card, so
the player also runs a mix of that card alone until the card is done. A line of the mix (`kind: standing`) has no tap: for one the
player runs such a mix for as long as its bar takes.

`STAND_INS` is what the records or the engine lack and the play can't go on without. Each has the name that `waits.py` holds rows by."""
import json
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from typing import Any

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.skills.tops import NEW, reach
from ashfall_app.economy.state import CardShare
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, MixId, SkillId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Action, RunMix, SaveMix, SceneShown, Send
from ashfall_app.game.api import Done, act, advance, new_save, view, visit
from ashfall_app.game.save import Save
from tests.design.opening.opening_sheets import rows, with_the_opening
from tests.economy.small import DAY, HOUR

Row = dict[str, Any]
NEW_NAMES = {"scavenge": "scavenge_opening"}
"""Main's names that the sheets had to change."""
HANDS = MixId("hands")
FIRST = {"gather_wood": "damp_wood", "scavenge_opening": "stones", "forage": "roots"}
"""The lines whose first bar brings a scene, by a store that only they fill until then."""
SKILLS = ("scavenging", "woodcutting", "foraging")


def _card(r: Row) -> Row:
    if r["who"] == "nobody":
        r = r | {"who": None}
    if r["stages"] and r["stages"] > 1 and not r.get("passes"):
        r = r | {"again": "tap"}
    return r


def _beat(r: Row, endless: set[str]) -> Row:
    card = r["when"].removeprefix("done:")
    return r | {"when": f"first_{card}"} if card in FIRST else r | {"when": f"stage:{card}>=1"} if card in endless else r


def catalogue(whole: bool = False) -> tuple[Catalogue, tuple[str, ...]]:
    """With only the stretch after the opening, unless `whole`: a play then takes a tenth of the time, and comes to the same."""
    found, cards = with_the_opening(), rows("play")
    endless = {r["id"] for r in cards if r["stages"] is None}
    firsts = [{"id": f"first_{card}", "kind": "flag", "odd": True, "about": "a stand-in"} for card in FIRST]
    levels = [{"state": f"first_{card}", "measures": "store", "of": store, "set": "at_least", "level": 1, "ends": None, "source": "a stand-in"}
              for card, store in FIRST.items()]
    made = {"play": [_card(r) for r in cards], "beats": [_beat(r, endless) for r in rows("beats")],
            "states": [*rows("states"), *firsts], "thresholds": [*rows("thresholds"), *levels]}
    if not whole:
        found = {path: text for path, text in found.items() if "/" not in path or path.split("/")[0] in ("i-0", "i-1")}
    found |= {f"i-0/{kind}.jsonl": "\n".join(map(json.dumps, records)) for kind, records in made.items()}
    return compile_found(found)


@dataclass
class Player:
    made: Catalogue
    save: Save
    seen: list[Row] = field(default_factory=list[Row])
    refused: list[Row] = field(default_factory=list[Row])
    mix: MixId | None = None
    """The one that runs when no tap has the hands."""
    tap: CardId | None = None
    until: int | None = None
    """When the bar of a line that was tapped is full."""
    keeps: dict[str, tuple[int, int]] = field(default_factory=dict[str, tuple[int, int]])
    """The card that main's own rule taps, by the store it watches: at or under the first amount, until the second."""
    filling: set[str] = field(default_factory=set[str])
    open: set[tuple[str, str]] = field(default_factory=set[tuple[str, str]])

    def note(self, at: int, kind: str, id: str, **more: Any) -> None:
        self.seen.append({"at": at, "kind": kind, "id": id, **more})

    def do(self, at: int, action: Action) -> bool:
        got = act(self.save, self.made, at, action, self.save.actions)
        if not isinstance(got, Done):
            self.refused.append({"at": at, "action": repr(action), "why": got.why.value})
            return False
        self.save = got.save
        self.told(at, got)
        return True

    def told(self, at: int, got: Any) -> None:
        for scene in got.scenes:
            self.note(at, "scene", str(scene.beat))
            for said in scene.lines:
                self.note(at, "line", str(said.line))
        for scene in got.scenes:
            self.do(at, SceneShown(scene.beat))

    def hands_to(self, at: int, card: CardId) -> None:
        self.tap = card
        self.do(at, SaveMix(HANDS, (CardShare(card, 10_000),), "hands"))
        self.do(at, RunMix(PLAYER, HANDS))

    def hands_back(self, at: int) -> None:
        self.tap = self.until = None
        if self.mix:
            self.do(at, RunMix(PLAYER, self.mix))
        else:
            self.do(at, SaveMix(HANDS, (), "hands"))

    def tapped(self, at: int, name: str) -> None:
        card = self.made.cards[CardId(NEW_NAMES.get(name, name))]
        if card.standing:
            self.hands_to(at, card.id)
            self.until = at + int(card.work_hh[0].value * HOUR)
            return
        self.do(at, Send(card.id, ()))
        state = self.save.economy.cards.get(card.id)
        if state and state.work is not None and not card.passes:
            self.hands_to(at, card.id)

    def row(self, r: Row) -> None:
        at = r["at"]
        match r["do"]:
            case "tap":
                self.tapped(at, r["id"])
            case "save_mix":
                self.mix = self.mix or MixId(r["id"])
                self.do(at, SaveMix(MixId(r["id"]), tuple(CardShare(CardId(str(NEW_NAMES.get(c, c))), n) for c, n in r["shares"].items()), r["id"]))
            case "switch_mix":
                self.mix = MixId(r["id"])
                if self.tap is None:
                    self.do(at, RunMix(PLAYER, self.mix))
            case "orders":
                self.keeps = {o["then"]: (o["value"], o["release"]) for o in r["orders"] if o["then"] == "lay_to_dry"}
            case other:
                raise ValueError(other)

    def levels(self, save: Save) -> tuple[int, ...]:
        return tuple(reach(save.economy.skills.get(SkillId(s), NEW), self.made.effects).level for s in SKILLS)

    def step(self, to: int) -> int:
        """On to `to`, or to the first second before it at which something happened."""
        def happened(at: int) -> bool:
            came = advance(self.save, self.made, at)
            return bool(came.finished or came.save.story.landed) or self.levels(came.save) != was
        now, was = self.save.economy.time, self.levels(self.save)
        if happened(to):
            low, high = now, to
            while high - low > 1:
                middle = (low + high) // 2
                low, high = (low, middle) if happened(middle) else (middle, high)
            to = high
        came = advance(self.save, self.made, to)
        for done in came.finished:
            self.note(done.at, "done", str(done.card), stage=done.stage)
        got = visit(came.save, self.made, to, False)
        ended = {(str(e.result.finish.card), e.result.finish.stage): e.result.lines for e in got.ended}
        for done in came.finished:
            for said in ended.get((str(done.card), done.stage), ()):
                self.note(done.at, "line", str(said.line))
        self.save = got.save
        self.told(to, got)
        for skill, before, after in zip(SKILLS, was, self.levels(self.save), strict=True):
            if after > before:
                self.note(to, "level", skill, level=after)
        if self.tap and (to == self.until or any(done.card == self.tap for done in came.finished)):
            self.hands_back(to)
        self.rules(to)
        self.opens(to)
        return to

    def rules(self, at: int) -> None:
        for name, (least, enough) in self.keeps.items():
            amount = amount_in(self.save.economy, StoreId("dry_wood"))
            if amount <= least * QUANTITY_SCALE:
                self.filling.add(name)
            elif amount >= enough * QUANTITY_SCALE:
                self.filling.discard(name)
            state = self.save.economy.cards.get(CardId(name))
            if name in self.filling and not (state and state.tapped):
                self.do(at, Send(CardId(name), ()))

    def opens(self, at: int) -> None:
        shown = view(self.save, self.made)
        now = {("card", str(c.card)) for c in shown.cards} | {("store", str(s.store)) for s in shown.stores}
        for what, name in sorted(now - self.open):
            self.note(at, "opens", name, what=what)
        self.open |= now


def begun(made: Catalogue) -> Player:
    save = new_save(made, 7, DAY)
    skills = {SkillId(s): replace(NEW, old=1) for s in SKILLS}
    player = Player(made, visit(replace(save, economy=replace(save.economy, skills=skills)), made, 0, True).save)
    player.opens(0)
    return player


def stops(player: Player, acts: Iterator[Row], to: int) -> None:
    """Every act at its second, and nothing after `to`."""
    for r in acts:
        if r["at"] > to:
            break
        while player.save.economy.time < r["at"]:
            player.step(min(r["at"], player.until or r["at"]))
        player.row(r)
        player.opens(r["at"])
    while player.save.economy.time < to:
        player.step(min(to, player.until or to))


def play(acts: Iterator[Row], to: int) -> Player:
    made, _ = catalogue()
    player = begun(made)
    stops(player, acts, to)
    return player
