"""Plays the `act` rows of a recording on the new engine, through the game's own actions at the recorded seconds, and lists what came
of them, each with its second. A tap there isn't enough for is tried again until there is, as main's player takes a step once it can.

A line of the mix (`kind: standing`) has no tap here: for one the player runs a mix of it alone for as long as its bar takes.

It sets no rule of its own on drying_wall: a recording ends with the opening."""
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cache
from typing import Any

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.ids import PLAYER, CrewId
from ashfall_app.economy.skills.tops import NEW, reach
from ashfall_app.economy.state import AmountMark, CardShare, MixRule, OnStore, Otherwise, TapRule
from ashfall_app.engine.core.ids import AnswerId, CardId, MixId, OfferId, SkillId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Action, GiveAnswer, RunMix, SaveMix, SceneShown, Send, SetRules, Why
from ashfall_app.game.api import Advanced, Done, act, advance, new_save, view, visit
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Result
from tests.design.design_sheets import compiled_found
from tests.design.opening.opening_sheets import NEW_NAMES, first_two
from tests.economy.small import DAY, HOUR

Row = dict[str, Any]
HANDS = MixId("hands")
CREW = CrewId("n1")
SKILLS = ("scavenging", "woodcutting", "foraging", "cooking")
"""Main starts every skill at level 1."""
TOO_EARLY = (55, 56)
"""Taps of the recording that main refuses too, by number. Its player comes back to them with a tap of its own."""
FELT = ("cold", "hungry", "tired")
"""The states that main shows as chips."""


@cache
def catalogue(whole: bool = False) -> tuple[Catalogue, tuple[str, ...]]:
    """With only the stretch after the opening, unless `whole`: a play then takes a tenth of the time, and comes to the same."""
    return compiled_found() if whole else compile_found(first_two())


@dataclass
class Player:
    made: Catalogue
    save: Save
    seen: list[Row] = field(default_factory=list[Row])
    refused: list[Row] = field(default_factory=list[Row])
    short: list[Send] = field(default_factory=list[Send])
    """Taps that wait for there to be enough."""
    mix: MixId | None = None
    """The one that runs when no tap has the hands."""
    tap: CardId | None = None
    until: int | None = None
    """When the bar of a line that was tapped is full."""
    open: set[tuple[str, str]] = field(default_factory=set[tuple[str, str]])
    landed: set[str] = field(default_factory=set[str])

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
        """A scene with no words is never shown, but what waits for it goes on."""
        now = {str(beat) for beat in self.save.story.seen} | {str(scene.beat) for scene in got.scenes}
        for beat in sorted(now - self.landed - {str(scene.beat) for scene in got.scenes}):
            self.note(at, "scene", beat)
        self.landed |= now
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

    def tapped(self, at: int, name: str, again: bool) -> None:
        card = self.made.cards[CardId(NEW_NAMES.get(name, name))]
        if card.standing:
            self.hands_to(at, card.id)
            self.until = at + int(card.work_hh[0].value * HOUR)
            return
        tap = Send(card.id, ())
        self.short = [t for t in self.short if t != tap]
        if not self.do(at, tap) and again and self.refused[-1]["why"] == Why.SHORT.value:
            self.short.append(tap)

    def goes(self, save: Save, tap: Send) -> bool:
        return isinstance(act(save, self.made, save.economy.time, tap, save.actions), Done)

    def row(self, r: Row) -> None:
        at = r["at"]
        match r["do"]:
            case "tap":
                self.tapped(at, r["id"], r["n"] not in TOO_EARLY)
            case "save_mix":
                self.mix = self.mix or MixId(r["id"])
                self.do(at, SaveMix(MixId(r["id"]), tuple(CardShare(CardId(str(NEW_NAMES.get(c, c))), n) for c, n in r["shares"].items()), r["id"]))
            case "switch_mix":
                self.mix = MixId(r["id"])
                if self.tap is None:
                    self.do(at, RunMix(PLAYER, self.mix))
            case "orders":
                hers = [o for o in r["orders"] if isinstance(o["then"], str) and o["then"].startswith("n1_")]
                self.do(at, SetRules(PLAYER, tuple(self.rule(at, o) for o in r["orders"] if o not in hers)))
                if hers:
                    self.do(at, SetRules(CREW, tuple(self.rule(at, o) for o in hers)))
            case "answer":
                self.do(at, GiveAnswer(OfferId(str(NEW_NAMES.get(r["id"], r["id"]))), AnswerId(r["answer"].removeprefix("o_cart_"))))
            case other:
                raise ValueError(other)

    def rule(self, at: int, order: Row) -> TapRule | MixRule:
        """Only the player's rules tap a card: one of hers runs a mix of its card alone."""
        then: Any = order["then"]
        when = Otherwise() if order["when"] == "AfterTime" else OnStore(StoreId(order["subject"]["store"]), False, AmountMark(order["value"] * QUANTITY_SCALE), AmountMark(order["release"] * QUANTITY_SCALE))
        if not isinstance(then, str):
            return MixRule(when, MixId(then["mix"]))
        if not then.startswith("n1_") and isinstance(when, OnStore):
            return TapRule(when, CardId(then))
        if all(m.id != then for m in self.save.economy.mixes):
            self.do(at, SaveMix(MixId(then), (CardShare(CardId(then), 10_000),), then))
        return MixRule(when, MixId(then))

    def levels(self, save: Save) -> tuple[int, ...]:
        return tuple(reach(save.economy.skills.get(SkillId(s), NEW), self.made.effects).level for s in SKILLS)

    def felt(self, save: Save) -> tuple[bool, ...]:
        facts = facts_of(save, self.made, Seam())
        return tuple(facts.holds(Atom(Fact.STATE, name)) for name in FELT)

    def chips(self, at: int, was: tuple[bool, ...]) -> None:
        for name, before, now in zip(FELT, was, self.felt(self.save), strict=True):
            if now is not before:
                self.note(at, "chip", name, on=now)

    def step(self, to: int) -> int:
        """On to `to`, or to the first second before it at which something happened."""
        def happened(at: int) -> bool:
            nonlocal came
            got = advance(self.save, self.made, at)
            found = (bool(got.finished or got.save.story.landed) or self.levels(got.save) != was or self.felt(got.save) != felt
                     or any(self.goes(got.save, tap) for tap in self.short))
            if found or at == to:
                came = got
            return found
        now, was, felt = self.save.economy.time, self.levels(self.save), self.felt(self.save)
        came: Advanced | None = None
        if happened(to):
            low, high = now, to
            assert came
            tries = [at for done in came.finished[:1] for at in (done.at, done.at - 1)]
            while high - low > 1:
                at = tries.pop(0) if tries else (low + high) // 2
                if low < at < high:
                    low, high = (low, at) if happened(at) else (at, high)
            to = high
        assert came
        for done in came.finished:
            self.note(done.at, "done", str(done.card), stage=done.stage)
        got = visit(came.save, self.made, to, False)
        ended = {(str(e.result.finish.card), e.result.finish.stage): e.result.lines for e in got.ended if isinstance(e.result, Result)}
        for done in came.finished:
            for said in ended.get((str(done.card), done.stage), ()):
                self.note(done.at, "line", str(said.line))
        self.save = got.save
        self.told(to, got)
        for skill, before, after in zip(SKILLS, was, self.levels(self.save), strict=True):
            if after > before:
                self.note(to, "level", skill, level=after)
        self.chips(to, felt)
        if self.tap and (to == self.until or any(done.card == self.tap for done in came.finished)):
            self.hands_back(to)
        for tap in tuple(self.short):
            if self.goes(self.save, tap):
                self.do(to, tap)
                self.short.remove(tap)
        self.opens(to)
        return to

    def opens(self, at: int) -> None:
        shown = view(self.save, self.made)
        now = {("card", str(c.card)) for c in shown.cards} | {("store", str(s.store)) for s in shown.stores}
        if shown.opened:
            now |= {("feature", p.value) for p in shown.opened.parts} | {("skill", str(s)) for s in shown.opened.skills}
        for what, name in sorted(now - self.open):
            self.note(at, "opens", name, what=what)
        self.open |= now


def begun(made: Catalogue) -> Player:
    save = new_save(made, 7, DAY)
    player = Player(made, visit(save, made, 0, True).save)
    player.opens(0)
    player.chips(0, (False,) * len(FELT))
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
