"""The end of a night. At the dawn, with the night's use over (it runs in the loop), some of what
is left spoils and then what the night brought comes in."""
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.cards import Due
from ...design.conditions import Fact, Facts
from ...design.effects import CardTarget, Per
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..bill.first_day import held as held_back
from ..bill.paying import Billed, take
from ..cardlife.bar import paled
from ..cardlife.hurts import healed
from ..changes import held, shift
from ..working.feeding import relit
from ..hands.claims import owe
from ..live import LiveFacts
from ..measures import DAYS, DUG, PEN_UNFED, PENNED
from ..plan import NIGHTFALL, POST_MEALS, town_stores
from .lenses import cracked
from .raids import raided
from .sheets import lesson
from .places import worn
from .post import burned, landed
from .road import on_road, rested
from .weekly import every_week
from ..settling.day import brought
from ..shares import NONE
from ..state import UNTOUCHED, Economy
from ..limits.floors import spare
from ..limits.kinds import of_other_hands
from ..stores import MEALS, Town, acts, amount_in, amounts

STONES = StoreId("stones")
"""`nightly` counts in stones (design/records.py)."""
A_DAY = 86_400
SPOILED = "spoiled:"
"""A tally by season and rate: when a rate that acts once a season did."""


@dataclass(frozen=True)
class Dawned:
    """The town as the night's own amounts leave it, for whoever adds something to a dawn."""

    town: Town
    turn: bool
    bill: Due | None
    """What of the season's bill falls due."""
    visited: bool
    seed: int
    seen_week: bool = False
    first_days: bool = False
    """Of a season, up to its tenth."""


def mixed(dawned: Dawned) -> Economy:
    """What pays so many dawns after hours were worked off, each at its own dawn. The claim goes with the last."""
    town = dawned.town
    for claim in town.economy.claims:
        if claim.done_at is None:
            continue
        waits = [(e, e.after.days) for e in town.plan.awaiting.get(claim.source, ()) if e.after]
        dawns = math.ceil(Fraction(town.economy.time - claim.done_at, A_DAY))
        for effect in (e for e, days in waits if days == dawns and acts(town, e)):
            for store, n in amounts(town, effect):
                town = _by(town, store, int(n * QUANTITY_SCALE), effect.past_floor, once=True)
        if dawns >= max((days for _, days in waits), default=0):
            town = replace(town, economy=replace(town.economy, claims=tuple(c for c in town.economy.claims if c != claim)))
    return town.economy


def mended(dawned: Dawned) -> Economy:
    """Whoever a hurt has kept off some work for long enough. Item E5 brings the beds, and S5 the sick."""
    return healed(dawned.town)


def bars_down(dawned: Dawned) -> Economy:
    return paled(dawned.town)


def banked(dawned: Dawned) -> Economy:
    """What a state takes each night (`nightly`): what is at home first and the rest out of its heap, or none where the two together
    hold too few. A tally of the state's own name says that last night was one of those."""
    town = dawned.town
    for state in town.plan.catalogue.states.values():
        if not state.nightly:
            continue
        short = town.facts.holds(state.nightly[0])
        if short:
            need = int(state.nightly[1] * QUANTITY_SCALE)
            home = min(need, amount_in(town.economy, STONES))
            heap = town.plan.catalogue.behind.get(STONES)
            if home + (amount_in(town.economy, heap) if heap else 0) >= need:
                for store, part in ((STONES, home), (heap, need - home)):
                    if store and part:
                        town = _by(town, store, -part)
                short = False
        tallies = {name: at for name, at in town.economy.tallies.items() if name != state.id}
        if short:
            tallies[state.id] = town.economy.time
        town = replace(town, economy=replace(town.economy, tallies=tallies))
    return town.economy


def worked(dawned: Dawned) -> Economy:
    return relit(dawned.town)


def glass(dawned: Dawned) -> Economy:
    return cracked(dawned.town, dawned.visited, dawned.seed)


def taught(dawned: Dawned) -> Economy:
    return lesson(dawned.town)


def printed(dawned: Dawned) -> Economy:
    """What the lines count by the day (item E9)."""
    return dawned.town.economy


SEAMS: tuple[Callable[[Dawned], Economy], ...] = (mixed, mended, bars_down, banked, worked, glass, taught, printed)


def passed(dawned: Dawned) -> Billed:
    """What spoils of what the night left, then what it brought, then each item's own, the season's bill and the raids."""
    economy = dawned.town.economy
    counted = _days_counted(dawned.town)
    night = replace(economy, tallies=counted, dusk=economy.time + NIGHTFALL)
    town = _brought(_owed(_spoiled(replace(dawned.town, economy=night, facts=_recounted(dawned.town, counted)))))
    town = replace(town, economy=burned(town))
    town = replace(town, economy=_put_up(town))
    for seam in SEAMS:
        town = replace(town, economy=seam(replace(dawned, town=town)))
    paid = take(town, dawned.bill) if dawned.bill else Billed(town.economy)
    town = replace(town, economy=raided(replace(town, economy=paid.economy), dawned.seen_week, dawned.visited, dawned.seed))
    economy = landed(replace(town, economy=on_road(town, dawned.seen_week, dawned.first_days)))
    economy = every_week(replace(town, economy=economy))  # after the raids: none takes what these bring
    economy = worn(replace(town, economy=economy)) if dawned.turn else economy
    return Billed(rested(economy) if dawned.turn or dawned.bill and not held_back(town.economy) else economy, paid.sets)


def _put_up(town: Town) -> Economy:
    """A day of what others put up of a card, at no price to the town. Their stage is the one the town had under way, so what was
    paid for that stays spent."""
    economy = town.economy
    for effect in of_other_hands(town.plan.catalogue):
        if not acts(town, effect):
            continue
        assert isinstance(effect.amount, Fraction)
        for card in (t.card for t in effect.within if isinstance(t, CardTarget)):
            state = economy.cards.get(card, UNTOUCHED)
            stages = town.plan.catalogue.cards[card].stages or 0
            if state.stage < stages:
                put = replace(state, stage=min(stages, state.stage + int(effect.amount)), work=None, ends=None, paid={}, held=False)
                economy = replace(economy, cards={**economy.cards, card: put})
    return economy


def _recounted(town: Town, tallies: Mapping[str, int]) -> Facts:
    """The facts with `pen_unfed` as this dawn counted it, which what the night brought goes by."""
    facts = LiveFacts(town.plan, town.facts)
    facts.count({PEN_UNFED: PEN_UNFED in tallies})
    return facts


def _days_counted(town: Town) -> dict[str, int]:
    tallies = dict(town.economy.tallies)
    for name, when in DAYS.items():
        if name in town.plan.catalogue.states and town.facts.holds(when):
            tallies[name] = tallies.get(name, 0) + 1
    tallies.pop(PEN_UNFED, None)
    if town.facts.holds(PENNED) and tallies.get(DUG) != town.economy.dusk:
        tallies[PEN_UNFED] = town.economy.time
    return tallies


def _brought(town: Town) -> Town:
    for store, n in sorted(brought(town).items()):
        town = _by(town, store, int(n * QUANTITY_SCALE))
    return town


def _by(town: Town, store: StoreId, by: int, past_floor: bool = False, once: bool = False) -> Town:
    room = held(town, store).room
    by = by if past_floor else max(by, -spare(town, store))
    return replace(town, economy=shift(town, store, by if once or room is None else min(by, room)))


def _owed(town: Town) -> Town:
    """What a season takes of somebody's day, at its first dawn that the rate holds at. `_spoiled` has let go of the last season's marks."""
    for effect in town.plan.owed_season:
        mark = f"{SPOILED}{town.facts.value((Fact.STATE, 'season'))}:{effect.id}"
        if mark not in town.economy.tallies and acts(town, effect):
            economy = owe(town, effect)
            town = replace(town, economy=replace(economy, tallies={**economy.tallies, mark: economy.time}))
    return town


def _spoiled(town: Town) -> Town:
    """The largest part that any rate takes of a store, and no other's; of the post's, each rate takes its own (EN161). A rate that is
    `per: season` acts at the first dawn of a season that it holds at, and has then acted even where another took more."""
    season = f"{SPOILED}{town.facts.value((Fact.STATE, 'season'))}:"
    tallies = {name: at for name, at in town.economy.tallies.items() if not name.startswith(SPOILED) or name.startswith(season)}
    parts: dict[StoreId, Fraction] = {}
    for effect in town.plan.spoiling:
        if not acts(town, effect) or season + effect.id in tallies:
            continue
        if effect.per is Per.SEASON:
            tallies[season + effect.id] = town.economy.time
        for store in town_stores(effect):
            assert isinstance(effect.amount, Fraction)
            before = parts.get(store, NONE)
            parts[store] = before + effect.amount if store == POST_MEALS else max(before, effect.amount)
    town = replace(town, economy=replace(town.economy, tallies=tallies))
    for store, part in sorted(parts.items()):
        spoiled = int(amount_in(town.economy, store) * part)
        # EN161: the post's own store stays as it is. The carts make it up out of the town's meals, as far as there are any.
        town = _by(town, MEALS if store == POST_MEALS else store, -spoiled)
    return town
