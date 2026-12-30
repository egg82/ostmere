"""One visit of the player: the page opened, what it shows looked at, questions answered, a stay with taps, then the town set up for
the time away."""
import random

from ashfall_app.engine.core.ids import CardId
from ashfall_app.game import actions as a

from .policy import Policy
from .see import Pick, picks, press, startable
from .mixes import set_mixes
from .tend import fill_next, order_jobs, set_rules, send_parties, waiting_goals
from .town import Town
from .wander import send_party, wander

SCENES = 60


class Visit:
    def __init__(self, town: Town, policy: Policy, at: int, next_at: int) -> None:
        self.town, self.policy, self.now, self.next_at = town, policy, at, next_at
        self.refused: list[CardId] = []
        """The jobs for others whose send was refused."""

    def act(self, action: a.Action, offer: bool = False) -> bool:
        return self.town.act(self.now, action, offer)

    @property
    def random(self) -> bool:
        return self.policy.jobs == "random"

    def odd(self, seconds: int) -> int:
        """The random player taps at any time; the other one as soon as it can."""
        return random.Random(f"{self.policy.seed}:{self.now}:pause").randint(2, 300) if self.random else seconds

    def pause(self, seconds: int) -> None:
        """The player stays on the page while the time passes."""
        self.now += max(1, seconds)
        self.town.open(self.now, False)

    def read(self) -> None:
        for _ in range(SCENES):
            self.town.look(self.now)
            scene = self.town.view().scene
            if scene is None or not self.act(a.SceneShown(scene.beat)):
                return

    def answer(self) -> None:
        for asked in [q.question for q in self.town.view().questions]:
            q = next((q for q in self.town.view().questions if q.question == asked), None)   # an answer before it may have cost what this one needs
            if q is None or q.row_line is not None:   # answered, and only that: one that a card tells of (`told`) stays open until it is
                continue
            able = [str(x.answer) for x in q.answers if x.refusal is None]
            named = self.policy.answers.get(str(q.question))
            if able:
                pick = named if named in able else self.policy.pick(self.policy.default, able, q.question)
                self.act(a.GiveAnswer(q.question, next(x.answer for x in q.answers if str(x.answer) == pick)), offer=True)

    def _choose(self, found: list[Pick]) -> Pick:
        return self.policy.pick("random" if self.policy.jobs == "random" else "first", found, self.now, "job")

    def stay(self) -> None:
        """Look, answer, tap what takes no hands, tap one job, wait out its round; until the stay is over or nothing is left."""
        end, dead = self.now + self.policy.stay_s, set[object]()
        self._clear_next()
        while self.now < end:
            self.read()
            self.answer()
            self.read()
            view = self.town.view()
            if view.away_on is not None:
                return
            found = [x for x in picks(view) if x.card not in dead]
            if not found:   # nothing leads anywhere: anything offered, another each time
                found = [self.policy.pick("random", left_over, self.now)] if (left_over := [
                    x for x in view.cards if startable(x) and x.card not in dead]) else []
            free = [x for x in found if x.queue_as is None]
            if free:
                card = self._choose(free)
                dead.add(card.card)
                if self.act(press(view, card), offer=True):
                    self.pause(self.odd(2))
                    continue
                view, found = self.town.view(), [x for x in found if x.card != card.card]
            left_for_later = {x.card for x in waiting_goals(self.policy, view)}
            waiting = [r for i, r in enumerate(view.queue.rows) if i != view.queue.on and getattr(r.entry, "card", None) not in left_for_later]
            jobs = [x for x in found if x.queue_as is not None]
            card = self._choose(jobs) if jobs and not waiting else None
            if card is not None and not self.act(press(view, card), offer=True):
                dead.add(card.card)
                continue
            if card is None and view.days[0].job is None and not waiting:
                return
            left = self._round()
            if left is not None:
                self.pause(min(left + 1 + (self.odd(1) - 1), max(1, end - self.now)))
            elif card is None or self.town.view().days[0].job is not None:
                return
            else:
                dead.add(card.card)   # done as it was tapped: the hands are free for the next

    def _clear_next(self) -> None:
        fill_next(self, clear_only=True)

    def _round(self) -> int | None:
        """Seconds to the end of the round under way, as the page tells it."""
        view = self.town.view()
        card = next((x for x in view.cards if x.card == view.days[0].job), None)
        if card is not None and card.step_ends_at is not None and card.step_ends_at > view.at:
            return card.step_ends_at - view.at
        if view.queue.on is not None and view.queue.rows[view.queue.on].left_s:
            return view.queue.rows[view.queue.on].left_s
        if card is not None and card.ready_at is not None and card.ready_at > view.at:
            return card.ready_at - view.at
        return None

    def play(self) -> None:
        self.town.open(self.now, True)
        self.read()
        self.stay()
        if self.random:
            send_party(self)
        send_parties(self)
        self.read()   # what came meanwhile stands over the page
        order_jobs(self)
        if not self.random or wander(self):
            set_rules(self)
            set_mixes(self)
            fill_next(self)
        self.read()
