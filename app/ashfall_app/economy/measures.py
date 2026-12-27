"""Every state the game counts for itself (EN13, EN82): one row each, a function and what makes its answer change. An item that
brings a count adds its row to ROWS and takes it off OWED. Where the sheets also set such a state, this count wins."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from functools import cached_property
from typing import Protocol

from ..design.catalogue import Catalogue
from ..design.conditions import Atom, Condition, Fact, Op, Value
from ..design.evaluate import first
from ..design.ids import PLAYER, StateId
from ..design.records import Question
from ..design.until_change.same import Same
from ..design.parts.worked_out import counted as is_counted
from ..engine.core.ids import SkillId, StoreId
from ..engine.core.units import QUANTITY_SCALE
from .working.feeding import GIVEN
from .nights.lenses import LENSES
from .hands.bar import is_full
from .limits import levels
from .nights.counted import COUNTED
from .nights.lamps import OIL_LOW, OIL_OUT, UNLIT, face_fell, walk_owed, days_of_oil, nights_of_oil, nights_of_oil_turns
from .nights.post import nights_left, post_dry
from .plan import FOOD, POST_FUEL, Plan
from .settling.day import Day
from .shares import NONE, Table, Worker
from .limits.held import EMPTY, SPENT, gone_out, spent, spent_turns
from .limits.inside import inside
from .limits.pot import dry, turns as turns_of_pot
from .stores import DRY_WOOD, EATS, LAMP_OIL, MEALS, Town, amount_in, is_out, mouths, tonight

WEEK = 7 * 86_400
CHITIN = StoreId("chitin")
LEAST_ANSWERS = 4
"""Before a way of answering is one (EN82)."""
LEAST_BURNED = 10
"""Meals (ruling 504)."""
FULL = "full:"
"""A tally by store: when it last became full. Absent while it isn't."""
ORE = StoreId("ore")
DUG = "dug"
"""A tally: the dusk of the last day that somebody was at the ore."""
PEN_UNFED = StateId("pen_unfed")
TOOK_PELTS = StateId("raid_took_pelts")
BAR_FULL = StateId("bar_full")
"""A tally by the state's own name, from the first claim on the player's day that has failed. It stays."""
_KINDS, _OF_THIS_ACT = Same[Mapping[str, int]](), Same[Mapping[str, int]]()


@dataclass(frozen=True)
class Seen:
    """What a count is read from."""

    town: Town
    table: Table
    full: frozenset[StoreId]
    workers: tuple[Worker, ...]
    day: Callable[[StoreId], Day]
    unread: frozenset[StateId] = frozenset()

    @cached_property
    def kinds(self) -> Mapping[str, int]:
        return _KINDS.of(self.town.facts.stands, lambda: _kinds(self.town, tuple(self.town.plan.catalogue.questions.values())))

    @cached_property
    def of_this_act(self) -> Mapping[str, int]:
        return _OF_THIS_ACT.of(self.town.facts.stands, lambda: _kinds(self.town, _of_this_act(self.town)))


type Turn = tuple[StoreId, int]
"""A store, and the engine units from which up an answer is one thing, and below which it is another."""


def _no_turns(_: Seen) -> tuple[Turn, ...]:
    return ()


class At(Protocol):
    @property
    def town(self) -> Town: ...

    @property
    def table(self) -> Table: ...

    @property
    def workers(self) -> tuple[Worker, ...]: ...


def last_work(at: At, to: int) -> SkillId | None:
    """EN155, over the time from now to `to`: of the skilled cards the player's hands are on, the one with the most of them, and of
    equal ones the earlier in their mix. Else as it was."""
    town, hands = at.town, at.table.each.get(PLAYER, {})
    if to == town.economy.time:
        return town.economy.last_work
    mix = dict.fromkeys(card for worker in at.workers if any(who == PLAYER for who, _ in worker.people)
                        for plan in worker.plans for card in plan)
    skilled = [(hands[card], skill) for card in mix
               if hands.get(card, NONE) > 0 and (skill := first(town.plan.catalogue.cards[card].skill, town.facts.holds))]
    return max(skilled, key=lambda found: found[0])[1] if skilled else town.economy.last_work


@dataclass(frozen=True)
class Row:
    value: Callable[[Seen], Value]
    turns: Callable[[Seen], tuple[Turn, ...]] = field(default=_no_turns)
    """Beside a store's emptying, filling and a week of standing full, which the loop stops at for every count."""


def _from(store: str, units: int, holds: bool = True) -> Row:
    """Whether the store has this many engine units or more, or with `holds` False, fewer."""
    turn = (StoreId(store), units)
    return Row(lambda seen: (amount_in(seen.town.economy, turn[0]) >= units) is holds, lambda _: (turn,))


def _at_least(store: str, whole: int) -> Row:
    return _from(store, whole * QUANTITY_SCALE)


def _under(store: str, whole: int) -> Row:
    return _from(store, whole * QUANTITY_SCALE, False)


def _left(store: StoreId, *wholes: int) -> Row:
    """The whole ones in a heap, and the numbers that conditions read it against. None where the save has no heap of it."""
    def left(seen: Seen) -> Value:
        return amount_in(seen.town.economy, store) // QUANTITY_SCALE if store in seen.town.economy.stores else None
    return Row(left, lambda _: tuple((store, whole * QUANTITY_SCALE) for whole in wholes))


def _out(store: StoreId) -> Row:
    """Empty, and where its state lists what goes out, with one of those out (ruling 529)."""
    def out(seen: Seen) -> bool:
        listed = seen.town.plan.catalogue.states[EMPTY[store]].goes_out
        return is_out(seen.town, store) and (not listed or bool(gone_out(seen.town, seen.table, store)))
    return Row(out)


def _unlit(state: StateId) -> Row:
    """Read at dusk, by economy/nights/lamps.py."""
    return Row(lambda seen: UNLIT + state in seen.town.economy.tallies)


LONG = 30 * 24
"""Hours of meals that are more than enough to start counting: design session 19's "past thirty days" (stores_long)."""


def _long(seen: Seen) -> int:
    """The least the meals store holds for more than that, by what is in it. None where nothing eats."""
    return int(LONG * seen.table.draws(MEALS) * QUANTITY_SCALE) + 1


def _lasts_long(seen: Seen) -> bool:
    return bool(seen.table.draws(MEALS)) and amount_in(seen.town.economy, MEALS) >= _long(seen)


def _holds(seen: Seen) -> bool:
    day = seen.day(MEALS)
    return day.draws <= day.comes


def _two_days(seen: Seen) -> int:
    """The same by day as by night."""
    nights = tonight(seen.town, DRY_WOOD)
    burn = sum((-line.want for line in seen.table.lines if line.store == DRY_WOOD and line.want < 0 and line.source not in nights), NONE)
    return int((burn * 48 + sum(nights.values(), NONE) * 2) * QUANTITY_SCALE)


def _lean(seen: Seen) -> bool:
    return amount_in(seen.town.economy, DRY_WOOD) < _two_days(seen)


def _bare(seen: Seen) -> bool:
    """Ruling 504: a day's food or less inside, or a fire there would take fewer than LEAST_BURNED meals. Only a scene that a visit
    brings reads it, and a visit works every count out afresh, so it has no turns."""
    found = inside(seen.town, MEALS)
    return found is None or found.there <= mouths(seen.town) * EATS * 24 * QUANTITY_SCALE or found.goes < LEAST_BURNED * QUANTITY_SCALE


def _full_for_a_week(seen: Seen, store: StoreId) -> bool:
    since = seen.town.economy.tallies.get(FULL + store)
    return since is not None and seen.town.economy.time - since >= WEEK


def _other_full(seen: Seen) -> bool:
    return any(_full_for_a_week(seen, s) for s in seen.town.plan.catalogue.stores if s != CHITIN)


def _kinds(town: Town, asked: tuple[Question, ...]) -> dict[str, int]:
    """Answers that stand, by kind."""
    out = {"yes": 0, "no": 0, "left": 0}
    for question in asked:
        given = town.facts.value((Fact.STATE, question.id))
        if given is not None:
            refused = any(a.id == given and a.refuses for a in (*question.answers, *question.changes))
            out["left" if given == "left" else "no" if refused else "yes"] += 1
    return out


def _of_this_act(town: Town) -> tuple[Question, ...]:
    """The questions of every stretch of the act that is open."""
    acts = {s.id: s.act for s in town.plan.catalogue.stretches}
    now = max((act for name, act in acts.items() if town.facts.value((Fact.OPENED, name))), default=None)
    return tuple(q for q in town.plan.catalogue.questions.values() if acts[q.stretch] == now)


def _mostly(kind: str) -> Callable[[Seen], bool]:
    def asked(seen: Seen) -> bool:
        kinds = seen.of_this_act
        return sum(kinds.values()) >= LEAST_ANSWERS and 2 * kinds[kind] > sum(kinds.values())
    return asked


def _mixed(seen: Seen) -> bool:
    given = sum(seen.of_this_act.values())
    return given >= LEAST_ANSWERS and not any(_mostly(kind)(seen) for kind in ("no", "left"))


def _all(kind: str) -> Row:
    return Row(lambda seen: seen.kinds[kind])


DAYS: Mapping[StateId, Condition] = {StateId("grown_days"): Atom(Fact.STATE, "table_way", Op.IS, "grown")}
"""Counts of the dawns that their condition holds at, which economy/night.py adds to. A tally of the state's own name."""

LEFT = (StateId("old_screen"),)
"""What the hand-over took apart (game/handover/move.py), each a tally of the state's own name. It stays."""

PENNED: Condition = Atom(Fact.DONE, "cage_gate")


def digging(plan: Plan, table: Table) -> bool:
    """Somebody is at the ore, whether or not there is room for what comes up."""
    return any(hands and (work := plan.catalogue.cards[card].standing) and ORE in dict(work.makes) for card, hands in table.hands.items())


ROWS: Mapping[StateId, Row] = {StateId(name): row for name, row in {
    "heap": _left(StoreId("heap"), 12), "near_roots": _left(StoreId("near_roots"), 200, 1),
    "post_fuel": _left(POST_FUEL), "nights_left": Row(lambda seen: nights_left(seen.town)), "post_dry": Row(lambda seen: post_dry(seen.town, seen.table.rates)),
    "no_meal": Row(lambda seen: dry(seen.town), lambda seen: turns_of_pot(seen.town)), **{str(state): _out(store) for store, state in EMPTY.items()},
    **{str(state): Row(lambda seen, state=state: spent(seen.town, state), lambda seen, state=state: spent_turns(seen.town.economy, state)) for state in SPENT}, "ash_short": _under("pale_ash", 10), "ash_some": _at_least("pale_ash", 1),
    "ash_forty": _at_least("pale_ash", 40), "ash_ready": _at_least("pale_ash", 300), "ash_ready_2": _at_least("pale_ash", 450),
    "hair_six": _at_least("wolf_hair", 6), "poles_enough": _at_least("long_poles", 24), "cord_enough": _at_least("cord", 480), "dust_full": _from("dust", 120 * QUANTITY_SCALE + 1),
    "wood_lean": Row(_lean, lambda seen: ((DRY_WOOD, _two_days(seen)),)),
    "oil_nights": Row(lambda seen: nights_of_oil(seen.town), lambda seen: nights_of_oil_turns(seen.town)),
    "stores_long": Row(_lasts_long, lambda seen: ((MEALS, _long(seen)),)),
    "stores_hold": Row(_holds), "stores_full": Row(lambda seen: seen.full.issuperset(FOOD)),
    "chitin_full": Row(lambda seen: _full_for_a_week(seen, CHITIN)), "other_full": Row(_other_full),
    "larder_bare": Row(_bare), "store_week": Row(lambda seen: any(_full_for_a_week(seen, s) for s in FOOD)),
    "plays_no": Row(_mostly("no")), "plays_left": Row(_mostly("left")), "tally_mixed": Row(_mixed),
    BAR_FULL: Row(lambda seen: BAR_FULL in seen.town.economy.tallies or is_full(seen.workers)),
    **{name: Row(lambda seen, name=name: name in seen.town.economy.tallies) for name in (PEN_UNFED, TOOK_PELTS)},
    **{name: Row(lambda seen, of=of: of(seen.town.economy)) for name, of in COUNTED.items()},
    **{name: Row(lambda seen, of=of: of(seen.town)) for name, of in {**GIVEN, **LENSES}.items()}, OIL_OUT: _unlit(OIL_OUT), OIL_LOW: _unlit(OIL_LOW), "face_fell": Row(lambda seen: face_fell(seen.town.economy)),
    "relight_due": Row(lambda seen: walk_owed(seen.town.economy)), "oil_holds": Row(lambda seen: days_of_oil(seen.town, seen.day(LAMP_OIL).comes) is None),
    "last_work": Row(lambda seen: str(seen.town.economy.last_work or "")), "night_now": Row(lambda seen: seen.town.economy.time >= seen.town.economy.dusk),
    "ward_stones": Row(lambda seen: amount_in(seen.town.economy, StoreId("ward_stones")) // QUANTITY_SCALE), "asked_yes": _all("yes"), "asked_no": _all("no"), "asked_left": _all("left"),
}.items()} | {name: Row(lambda seen, name=name: seen.town.economy.tallies.get(name, 0)) for name in DAYS} | {
    name: Row(lambda seen, name=name: name in seen.town.economy.tallies) for name in LEFT}

OWED: Mapping[str, tuple[str, ...]] = {
    "E3": ("jobs_over", "trade_most", "trade_least",
           "trade_tried_all", "vincent_high", "anne_high", "ursula_high", "oliver_high"),
    "E5": ("beds_more", "tahr_short", "party_out", "most_sent", "guard_hurt", "house_hurt", "house_mark_full",
           "game:mark"),
    "E8": ("name_never",), "E9": ("page_unread",),
    "E10": ("shelves_full", "oil_short", "oil_full", "relay_short", "runs_down"),
    "S1": ("poles_gone",),
    "S2": ("watch_full", "spare_kept", "order_short", "road_slack", "road_stretched", "causeway_dark"),
    "S4": ("walked_out", "pelts_short"), "S5": ("hand_past",),
    "S6": ("post_raided", "camp_raided", "watch_raided", "house_raided"), "S7": ("trouble_now", "trouble_who", "night_sleeper", "road_cleared"),
}
"""The ONE list of counts that a later item brings, by that item (L3 takes its own out of the catalogue). It only gets shorter. The state keeps what the save has."""


def check(catalogue: Catalogue) -> None:
    """Raises for a count that nothing works out and no item owes, and for a name that is on the list for nothing. What the hand-over carries a choice into is the story's, `odd` as it is."""
    counted = {s.id for s in catalogue.states.values() if is_counted(s) and s.level is None} - {r.to for r in catalogue.carried if r.values}
    if both := catalogue.levels.keys() & ROWS.keys():
        raise ValueError(f"{sorted(both)} have a level in the sheets and a row in economy/measures.py")
    owed = [StateId(name) for names in OWED.values() for name in names]
    if lost := counted - ROWS.keys() - rows_of(catalogue).keys() - set(owed):
        raise ValueError(f"nothing counts {sorted(lost)}: give each a row in economy/measures.py")
    if twice := {name for name in owed if name in ROWS or owed.count(name) > 1}:
        raise ValueError(f"take {sorted(twice)} off OWED")


def rows_of(catalogue: Catalogue) -> dict[StateId, Row]:
    rows = {name: row for name, row in ROWS.items() if (state := catalogue.states.get(name)) and is_counted(state)}
    short = (state.id for state in catalogue.states.values() if state.nightly)
    """Each night of too few is a tally of the state's own name (economy/night.py)."""
    return rows | {name: Row(lambda seen, name=name: name in seen.town.economy.tallies) for name in short}


def counts(seen: Seen) -> dict[StateId, Value]:
    return {**{name: row.value(seen) for name, row in rows_of(seen.town.plan.catalogue).items()}, **levels.held(seen.town, seen.table, seen.unread)}


def turns(seen: Seen) -> list[Turn]:
    return [*(turn for row in rows_of(seen.town.plan.catalogue).values() for turn in row.turns(seen)), *levels.turns(seen.town.plan.catalogue, seen.unread)]
