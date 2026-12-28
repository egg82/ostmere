"""What looks wrong, by what the views and saves say and nothing else. Each is counted, and the first of its kind and ids is a line
of the log with the save before it kept as `wrong-<n>.save`."""
import random
import traceback
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game import api
from ashfall_app.game.save import Save, encode
from ashfall_app.game.screen import View
from ashfall_app.game.views.choices import CardView

from .policy import Policy
from .see import level, offers
from .town import Line, Town

FATAL = ("raise", "differs")
"""The kinds that fail a play."""

type Told = tuple[int, str, str]
"""The second told, what of, and whose id."""


class Watch:
    def __init__(self, town: Town, policy: Policy, out: Path, write: Callable[[Line], None], tally: Counter[str]) -> None:
        self.town, self.policy, self.out, self._write, self.tally = town, policy, out, write, tally
        self._filed = set[tuple[str, ...]]()
        self._out_of_room = set[tuple[str, str]]()
        self._dry, self._accepted, self._seen = 0, 0, set[object]()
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
        return api.advance(save, self.town.catalogue, at).save

    def _told(self, save: Save, until: int, rng: random.Random) -> None:
        now = save.economy.time
        found = [t for t in told(api.view(save, self.town.catalogue)) if now + 1 < t[0] <= until]
        if not found:
            return
        at, what, whose = rng.choice(found)
        near = self._to(save, at - 1)
        then = api.view(near, self.town.catalogue)
        if (at, what, whose) not in (times := told(then)):
            new = next((t for t, w, i in times if (w, i) == (what, whose)), None)
            small = new is not None and abs(new - at) <= self.policy.skill_slack * (at - now)
            if not (small and grew(api.view(save, self.town.catalogue), then)):
                self.note("told-time", [what, whose, "moved-before"], save)
        elif not happened(api.view(self._to(near, at), self.town.catalogue), at, what, whose):
            self.note("told-time", [what, whose, "not-then"], save)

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


def grew(before: View, after: View) -> bool:
    """Whether a skill is at a higher level."""
    had = {s.skill: s.level for s in before.skills}
    return any(s.level > had.get(s.skill, s.level) for s in after.skills)


def happened(view: View, at: int, what: str, whose: str) -> bool:
    """Whether the view at that second no longer waits for what was told."""
    if what in ("full", "empty"):
        store = next((s for s in view.stores if str(s.store) == whose), None)
        held = None if store is None else level(view, store)
        if store is None or held is None:
            return True
        return held <= 0 if what == "empty" else store.cap is None or held * QUANTITY_SCALE >= store.cap
    card: CardView | None = next((x for x in view.cards if str(x.card) == whose), None)
    if card is None:
        return True
    if what == "back":
        return not card.out or card.back_at is not None and card.back_at > at
    then = {"ready": card.ready_at, "goes": card.goes_at, "step": card.step_ends_at}[what]
    return then != at
