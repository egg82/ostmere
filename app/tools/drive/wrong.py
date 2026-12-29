"""What looks wrong, by what the views and saves say and nothing else. Each is counted, and the first of its kind and ids is a line
of the log with the save before it kept as `wrong-<n>.save`."""
import random
import traceback
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.cards import paces
from ashfall_app.economy.loads.laying import price, seconds
from ashfall_app.economy.loads.lying import by_load
from ashfall_app.economy.state import Day, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import value_at
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game import api
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, encode
from ashfall_app.game.screen import View
from ashfall_app.game.show.desk import desk
from ashfall_app.game.views.choices import CardView

from .policy import Policy
from .see import level, offers
from .town import Line, Town

FATAL = ("raise", "differs")
"""The kinds that fail a play."""
TOLD_STEPS = 100
"""Advances that the check of one told time may cost, several halvings of two days."""

type Told = tuple[int, str, str]
"""The second told, what of, and whose id."""


class Watch:
    def __init__(self, town: Town, policy: Policy, out: Path, write: Callable[[Line], None], tally: Counter[str]) -> None:
        self.town, self.policy, self.out, self._write, self.tally = town, policy, out, write, tally
        self._filed = set[tuple[str, ...]]()
        self._out_of_room = set[tuple[str, str]]()
        self._dry, self._accepted, self._seen = 0, 0, set[object]()
        self._advances = 0
        town.wrong, town.viewed = self.note, self.stores

    def note(self, kind: str, ids: list[str], before: Save) -> None:
        self.tally[kind] += 1
        if (kind, *ids) in self._filed:
            return
        self._filed.add((kind, *ids))
        name = f"wrong-{len(self._filed)}.save"
        (self.out / name).write_text(encode(before))
        self._write({"do": "wrong", "after": self.town.n, "kind": kind, "ids": [*ids], "save": name})

    def stores(self, view: View) -> None:
        """A store below nothing, or past its room and still rising by the hour. What came whole stays past it (847), and rates stop
        at it; a load that comes again and stops at it is held by tests/economy/kept/test_past_room.py."""
        found = set[tuple[str, str]]()
        for store in view.stores:
            held = level(view, store)
            if held is None:
                continue
            kind = "below-nothing" if held < 0 else "over-cap" if (
                store.cap is not None and held * QUANTITY_SCALE > store.cap and store.now is not None and store.now.rate > 0) else None
            if kind:
                found.add((kind, str(store.store)))
        for kind, store in sorted(found - self._out_of_room):   # counted as it gets there, not at every look
            self.note(kind, [store], self.town.before or self.town.save)
        self._out_of_room = found

    def visit(self, marks: set[object]) -> None:
        """At a visit's end: so many in a row with nothing offered, nothing accepted and nothing new is a town that stands."""
        view = self.town.view()
        able = any(x.refusal is None for q in view.questions for x in q.answers)
        going = any(x.back_at or x.ready_at or (x.most and not x.lacks and not x.unmet_need) for x in view.cards)
        quiet = not (offers(view) or able or going or self.town.accepted > self._accepted or marks - self._seen)
        self._accepted, self._seen = self.town.accepted, self._seen | marks
        self._dry = self._dry + 1 if quiet else 0
        if self._dry == self.policy.dry_after:
            self.note("nothing-offered", [], self.town.save)

    def away(self, until: int) -> None:
        """Before the player is back at `until`: the told times that fall in between, and now and then one advance against the same
        time in steps. Both move copies, so the play is as it was."""
        save = self.town.save
        rng = random.Random(f"{self.policy.seed}:{save.economy.time}:watch")
        try:
            if rng.random() < self.policy.often["check_told"]:
                self._told(save, until, rng)
            if rng.random() < self.policy.often["check_steps"]:
                self._steps(save, until, rng)
        except Exception as e:
            self.note("raise", [type(e).__name__, "away"], save)
            (self.out / "error.txt").write_text(traceback.format_exc())

    def _to(self, save: Save, at: int) -> Save:
        self._advances += 1
        return api.advance(save, self.town.catalogue, at).save

    def _told(self, save: Save, until: int, rng: random.Random) -> None:
        """A time told stands for "at this pace" (1083): before it comes, it may move only at a second when a rate that feeds it does, or,
        a store's, when a round's payment leaves it or comes to it (1088)."""
        now = save.economy.time
        found = [t for t in told(api.view(save, self.town.catalogue)) if now + 1 < t[0] <= until]
        if not found:
            return
        at, what, whose = rng.choice(found)
        stop, first = self._advances + TOLD_STEPS, at
        while save.economy.time + 1 < at <= until:
            near = self._to(save, at - 1)
            if (at, what, whose) in told(api.view(near, self.town.catalogue)):
                self._then(near, at, what, whose)
                return
            moved = self._moves(save, at, what, whose, stop)
            if moved is None:
                self.note("told-unfinished", [what, whose, "step-limit"], save)
                return
            before, after = moved
            new = next((t for t, w, i in told(api.view(after, self.town.catalogue)) if (w, i) == (what, whose)), None)
            if self._feeds(before, what, whose) == self._feeds(after, what, whose) and not self._paid(before, after, at, what, whose):
                if new is None or abs(new - first) > self._load(before, what, whose)[0]:
                    self.note("told-time", [what, whose, "moved-before"], before)
                    return
            elif new is not None:
                first = new
            if new is None:
                return
            save, at = after, new

    def _then(self, near: Save, at: int, what: str, whose: str) -> None:
        """At the second told, from `near`, a second before it."""
        then = self._to(near, at)
        card = then.economy.cards.get(CardId(whose))
        if card is not None and card.held:   # it is done, and ends as the page opens (EN51)
            return
        if not happened(api.view(then, self.town.catalogue), at, what, whose, self._load(then, what, whose)[1]):
            self.note("told-time", [what, whose, "not-then"], near)

    def _moves(self, save: Save, at: int, what: str, whose: str, stop: int) -> tuple[Save, Save] | None:
        """The town a second before the view stops telling `at`, and as it does. `save` tells it, and a second before `at` doesn't.
        None where the steps run out first."""
        low, high = save, at - 1
        while high - low.economy.time > 1:
            if self._advances >= stop:
                return None
            middle = self._to(low, (low.economy.time + high) // 2)
            if (at, what, whose) in told(api.view(middle, self.town.catalogue)):
                low = middle
            else:
                high = middle.economy.time
        return low, self._to(low, high)

    def _paid(self, before: Save, after: Save, at: int, what: str, whose: str) -> bool:
        """Whether a store's level jumps where its time moved: at this second, or, the time withdrawn ahead of it, where `rate_until` ends."""
        if what not in ("full", "empty"):
            return False
        until = next((s.rate_until for s in api.view(after, self.town.catalogue).stores if str(s.store) == whose), None)
        end = until if until is not None and until < at else after.economy.time
        was, is_ = (next((s.now for s in api.view(self._to(before, t), self.town.catalogue).stores if str(s.store) == whose), None)
                    for t in (end - 1, end))
        return was is not None and is_ is not None and abs(value_at(is_, end) - value_at(was, end)) > 1   # 1: whole units round

    def _load(self, save: Save, what: str, whose: str) -> tuple[int, int]:
        """How far off a store's time may be, in seconds and in the store's units: one load of the player's rules that take of it (955)."""
        if what not in ("full", "empty"):
            return 0, 0
        d, store = desk(save, self.town.catalogue, Seam()), StoreId(whose)
        rules = d.save.economy.days.get(PLAYER, Day(None)).rules
        cards = [d.catalogue.cards[rule.card] for rule in rules if isinstance(rule, TapRule)]
        of = [card for card in cards if by_load(card) and card.standing and store in price(card)]
        return max((seconds(d.at.town, card) or 0 for card in of), default=0), max((price(card)[store] for card in of), default=0)

    def _feeds(self, save: Save, what: str, whose: str) -> object:
        """The rates that a time goes by: of a store, each line's and what loads take; of a card, the pace of its work."""
        d = desk(save, self.town.catalogue, Seam())
        lines = d.at.table.lines
        view = api.view(save, self.town.catalogue)
        if what in ("full", "empty"):
            of = sorted((str(x.source), x.gets, x.want) for x in lines if x.store == whose)
            return of, next((s.carted for s in view.stores if str(s.store) == whose), None)
        card = CardId(whose)
        fill = next((x.fill for x in view.cards if x.card == card), None)
        return (d.at.table.hands.get(card), paces(d.at.town, d.at.table.hands).get(card, (None, 0))[0],
                sorted((str(x.store), x.gets) for x in lines if x.source == whose), None if fill is None else fill.rate)

    def _steps(self, save: Save, until: int, rng: random.Random) -> None:
        now = save.economy.time
        if until <= now + 1:
            return
        stops = sorted({rng.randint(now + 1, until) for _ in range(rng.randint(2, 6))} - {until})
        stepped = save
        for at in (*stops, until):
            stepped = self._to(stepped, at)
        once = self._to(save, until)
        if encode(stepped) != encode(once):
            self.note("differs", [str(x) for x in (until - now, len(stops) + 1)], save)


def told(view: View) -> list[Told]:
    """The times the view says something happens at. A store's are said only up to `rate_until` (StoreView)."""
    out = [(at, what, str(x.card)) for x in view.cards for what, at in (("back", x.back_at), ("ready", x.ready_at), ("goes", x.goes_at),
                                                                        ("step", x.step_ends_at)) if at is not None]
    for s in view.stores:
        out += [(at, what, str(s.store)) for what, at in (("full", s.fills_at), ("empty", s.empties_at))
                if at is not None and (s.rate_until is None or at <= s.rate_until)]
    return out


def happened(view: View, at: int, what: str, whose: str, near: int = 0) -> bool:
    """Whether the view at that second no longer waits for what was told. `near` is what a store may still be short of it."""
    if what in ("full", "empty"):
        store = next((s for s in view.stores if str(s.store) == whose), None)
        held = None if store is None else level(view, store)
        if store is None or held is None:
            return True
        return held * QUANTITY_SCALE <= near if what == "empty" else store.cap is None or held * QUANTITY_SCALE >= store.cap - near
    card: CardView | None = next((x for x in view.cards if str(x.card) == whose), None)
    if card is None:
        return True
    if what == "back":
        return not card.out or card.back_at is not None and card.back_at > at
    then = {"ready": card.ready_at, "goes": card.goes_at, "step": card.step_ends_at}[what]
    return then != at
