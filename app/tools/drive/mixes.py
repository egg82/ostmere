"""The mixes the player keeps, for themselves, the town and the crews: a few jobs with food and wood always among them, set as soon as the
page has them and changed only at a visit, a share or two at a time, by what runs out or what a goal's job lacks."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ashfall_app.design.ids import PLAYER, CrewId
from ashfall_app.design.opening.opens import PagePart
from ashfall_app.economy.state import CardShare
from ashfall_app.economy.stores import DRY_WOOD, MEALS
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game import actions as a
from ashfall_app.game.screen import CardView, View
from ashfall_app.game.work import DayKind, DayView

from .see import fullness, goal_cards, level, makers, short

if TYPE_CHECKING:
    from .visit import Visit

JOBS = 4
"""In a new mix. One more can come in later."""
WHOLE, STEP, TOP = 10_000, 2_000, 6_000
"""Of a day: all of it, what one change moves, and what no job gets more of."""
LEAST = 1_500
"""Food and wood keep this much."""
RAW = StoreId("roots"), StoreId("meat")
"""What is eaten before there is a pot, the first first."""
CHANGES = 2
"""The most shares moved at a visit."""


def mixes_open(view: View) -> bool:
    """As client/src/reset/shell/parts.ts `partOpen` has it."""
    return view.opened is None or PagePart.MIX in view.opened.parts or bool(view.mixes)


def takes_of(view: View, day: DayView) -> list[CardView]:
    """The jobs that the page offers to a mix of this day (client, mixes/editor/offered.ts): none that people are picked for."""
    whole_crew = day.kind is DayKind.CREW and day.person is None
    return [x for x in view.cards if x.mixable and not x.most
            and (x.card in day.may_add or not whole_crew and not x.crews_job and x.theirs is None)]


@dataclass(frozen=True)
class Eyes:
    """What the player goes by for one day's mix."""

    visit: Visit
    view: View
    takes: frozenset[CardId]
    low: frozenset[StoreId]
    """Empty, or empty before the next visit."""
    others: bool
    """The mix is the town's or a crew's."""
    waits: dict[CardId, frozenset[StoreId]]
    """The jobs of anybody's mix that stand still, each with the stores that the page says it is short of."""

    def makes(self, card: CardId) -> bool:
        known = self.visit.town.catalogue.cards[card].standing
        return known is not None and bool(known.makes)

    def lays(self, card: CardId) -> list[StoreId]:
        """What the job uses up."""
        known = self.visit.town.catalogue.cards[card].standing
        said = next((x.inputs for x in self.view.cards if x.card == card), ())
        return [*(s for s, _ in (known.takes if known else ())), *(s for s, _, _ in said)]

    def job_for(self, store: StoreId, over: tuple[StoreId, ...] = ()) -> CardId | None:
        """Who brings the store: a job of this mix, and where that lacks something itself, or can't be in a mix, who brings that."""
        if store in over:
            return None
        found, down = [x.card for x in makers(self.view, [store])], (*over, store)
        for card in found:
            below = (self.job_for(s, down) for s in self.lays(card)
                     if s in self.low or s in self.waits.get(card, ()) or card not in self.takes)
            if job := next((x for x in below if x is not None), None):
                return job
            if card in self.takes:
                return card
        return None

    def staples(self) -> list[CardId]:
        """Food and wood."""
        cooks = [x.card for x in makers(self.view, [MEALS]) if x.card in self.takes][:1]
        found = [*cooks, self.job_for(MEALS) or next((job for s in RAW if (job := self.job_for(s))), None), self.job_for(DRY_WOOD)]
        return list(dict.fromkeys(x for x in found if x is not None))

    def for_goal(self) -> Iterator[CardId]:
        """The goal's own jobs, and who brings what they and the builds in sight lack. The player's own builds go by Next."""
        goal = goal_cards(self.view)
        yield from (x.card for x in goal if x.card in self.takes and (self.others or x.stages is None))
        yield from (job for x in goal for store in short(x) if (job := self.job_for(store)))

    def by_store(self) -> Iterator[CardId]:
        """Who fills the emptiest store."""
        rated = [(f, s.store) for s in self.view.stores if s.rated and not s.find and (f := fullness(self.view, s)) is not None and f < 0.999]
        yield from (job for _, store in sorted(rated) if (job := self.job_for(store)))

    def idles(self, card: CardId) -> bool:
        """All that it brings has no room."""
        made = [s for s in self.view.stores if card in s.made_by]
        return bool(made) and all((fullness(self.view, s) or 0) >= 0.999 for s in made)


def _low(visit: Visit, view: View) -> frozenset[StoreId]:
    """`level` is in whole ones."""
    return frozenset(s.store for s in view.stores if s.rated and not s.find and (h := level(view, s)) is not None
                     and (h < 1 or s.empties_at is not None and s.empties_at < visit.next_at))


def _waits(view: View) -> dict[CardId, frozenset[StoreId]]:
    return {card: frozenset(store for store, _ in why.short) for day in view.days for card, why in day.line_waits if why.short}


def _wanted(eyes: Eyes, has: dict[CardId, int]) -> list[CardId]:
    """What the page names for a need that is felt, what somebody eats or burns and is low, then what a goal's job lacks and nothing in
    the mix brings."""
    used = [MEALS, *(s.store for s in eyes.view.stores if s.drains)]
    out = [card for need in eyes.view.felt for card in need.helps   # a rest goes by Next, and more hands don't help a job that is short itself
           if card in eyes.takes and eyes.makes(card) and card not in eyes.waits]
    out += [job for store in dict.fromkeys(used) if store in eyes.low and (job := eyes.job_for(store))]
    out += [job for job in eyes.for_goal() if job not in has]
    return list(dict.fromkeys(out))[:CHANGES]


def _moved(eyes: Eyes, has: dict[CardId, int], job: CardId, keep: set[CardId]) -> dict[CardId, int]:
    """`has` with a step more of the job, from the one that idles, else the one with the most."""
    givers = [x for x in has if x != job and x not in keep and (x not in eyes.staples() or has[x] > LEAST)]
    if not givers or has.get(job, 0) >= TOP:
        return has
    giver = max(givers, key=lambda x: (eyes.idles(x), has[x]))
    left = has[giver] - STEP   # a crumb goes with the rest, but of food or wood
    by = STEP if left >= LEAST else has[giver] - (LEAST if giver in eyes.staples() else 0)
    out = {**has, giver: has[giver] - by, job: has.get(job, 0) + by}
    if len(out) > JOBS + 1:
        least = min((x for x in out if x != job and x not in eyes.staples()), key=lambda x: out[x], default=None)
        if least is not None:
            out[job] += out.pop(least)
    return {x: n for x, n in out.items() if n}


def _new(eyes: Eyes) -> dict[CardId, int]:
    jobs = list(dict.fromkeys((*eyes.staples(), *eyes.for_goal(), *eyes.by_store())))[:JOBS]
    each = WHOLE // len(jobs) if jobs else 0
    return {x: each + (WHOLE - each * len(jobs) if i == 0 else 0) for i, x in enumerate(jobs)}


def _changed(eyes: Eyes, has: dict[CardId, int]) -> dict[CardId, int]:
    there = {x.card for x in eyes.view.cards}
    for over in [x for x in has if x not in there]:   # another takes the share of a job that is over: food and wood first
        free, has = has[over], {x: n for x, n in has.items() if x != over}
        heir = next((x for x in (*eyes.staples(), *eyes.for_goal(), *eyes.by_store()) if x not in has), None) or min(has, key=lambda x: has[x], default=None)
        if heir is None:
            return _new(eyes)
        has = {**has, heir: has.get(heir, 0) + free}
    wanted = _wanted(eyes, has)
    at_share = [x for x in has if eyes.visit.town.catalogue.cards[x].at_share]   # it stands still without one
    for job in wanted:
        has = _moved(eyes, has, job, {*wanted, *at_share})
    return has


def set_mixes(visit: Visit) -> None:
    view = visit.town.view()
    if not visit.policy.mixes or not mixes_open(view):
        return
    town = next((d for d in view.days if d.kind is DayKind.TOWN_MIX and d.people), None)
    for who in [d.who for d in view.days if d.who == PLAYER or d is town or d.kind is DayKind.CREW]:
        _set_mix(visit, who)
    _give_shares(visit)


def _give_shares(visit: Visit) -> None:
    """A job that runs at a share and asks for one gets the most that a job gets, from all the others of the mix alike, as the keys on its
    card give it (client, work/ask.ts)."""
    for card in [x.card for x in visit.town.view().cards if x.share_ask and visit.town.catalogue.cards[x.card].at_share]:
        view = visit.town.view()
        day = next(d for d in view.days if d.who == PLAYER)
        mix = next((x for x in view.mixes if x.id == (day.running or day.active)), None)
        had = [p for p in mix.parts if not isinstance(p, CardShare) or p.card != card] if mix else []
        total = sum(p.share_bp for p in had)
        rest = [replace(p, share_bp=n) for p in had if (n := p.share_bp * (WHOLE - TOP) // max(total, WHOLE - TOP))]
        visit.act(a.StartShare(card, mix.id if mix else MixId(f"m_{PLAYER}"), (*rest, CardShare(card, TOP))))


def _set_mix(visit: Visit, who: str) -> None:
    view = visit.town.view()
    day = next(d for d in view.days if d.who == who)
    takes = frozenset(x.card for x in takes_of(view, day))
    if not takes or day.kind is DayKind.CREW and len(takes) < 2:   # a crew of one job has nothing to choose
        return
    eyes, mix = Eyes(visit, view, takes, _low(visit, view), who != PLAYER, _waits(view)), MixId(f"m_{who}")
    have = next((x for x in view.mixes if x.id == mix), None)
    has = {p.card: p.share_bp for p in have.parts if isinstance(p, CardShare)} if have else {}
    want = _changed(eyes, has) if has else _new(eyes)
    if not want:
        return
    if want != has and not visit.act(a.SaveMix(mix, tuple(CardShare(x, n) for x, n in want.items()), str(mix))):
        return
    if day.active != mix:
        visit.act(a.RunMix(PLAYER if who == PLAYER else CrewId(who), mix))
