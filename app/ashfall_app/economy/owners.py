"""Who brings each rate on a store, a need, a yield, a cap or the hours of a day that nothing in the economy does yet. Every other such rate has its
place in plan.py, is a line of the season's bill, or is a cost or a pay that changes.py takes."""
from collections import Counter
from collections.abc import Mapping, Set

from ..design.catalogue import Catalogue
from ..design.effects import (CardTarget, CrewTarget, Do, Effect, Event, Flow, Meant, Measured, On, Per, PersonTarget, SkillTarget, StateTarget,
                              StoreTarget, Target)
from ..design.compile.cards import stage_hours
from ..design.compile.heaps import at_place, on_heap
from ..design.parts.kept import Holder
from ..design.ids import EffectId
from .walkers.bar import of_a_night, of_a_walk
from .walkers.road_loads import rates as of_the_road
from .cardlife.odds import built
from .cardlife.places import seats
from .food import IN_THE_POT
from .working.chain import rates_of
from .nights.lamps import MEND
from .nights.lenses import CRACK
from .nights.jars import R_JAR
from .nights.sheets import R_DAWN_PRUDENCE, R_LETTERS_DAY, R_LIT_SHEETS, R_ONE_SHEET
from .hands.hours import HAND_HOURS, cost_in_hours, is_less
from .hands.gives import handed
from .hands.pace import shifts
from .limits.later import FIRST_GOODS, LATER, POOLS
from .limits.pools import crops, intakes, of_pools, warmed
from .limits.runs import of_beds, of_runs
from .nights.counted import SILVER, STONE
from .limits.kinds import COMB, HER_SHARE, counted, NIGHTS_OF_MEALS, NIGHTS_OF_WOOD, TURNS, NO_STORE, of_other_hands, POST_SAVED, brought_home, fewer_fed, fires, is_gift, none_comes_back, spoils, starts, AMOUNTS, CAPS
from .placing import turns
from .placing.scribes import clerk_rates
from .plan import HOURS, plan_of, town_stores
from .settling.counts import COUNTS, HAULERS, SUNK_STONE

RUNS = {*HOURS, Per.HAND_HOUR}
BY_WORKS = (EffectId("i-5/r_field"), EffectId("i-5/r_road"))
"""The `works` of the crew's row are what these say."""
SAID = (EffectId("iii-5/r_melt_next"), EffectId("iii-5/r_melt_after"))
"""These act by being read: a line's sum works out by one how many the next Clear brings, and nothing else goes by that number."""
BY_PARTY = tuple(EffectId(f"ii-2/r_haul_{site}") for site in ("road", "elk", "patch"))
"""A card's party does these: whoever is sent is busy for every other card until it is back (cardlife/parties.why_not), and at home
between its loads is still off the cards these reach (went.kept_home)."""
ELSEWHERE = (EffectId("ii-2/r_boar_thin"), EffectId("ii-5/r_post_fewer"), EffectId("v-3/r_piece_claim"), EffectId("ii-2/r_cache_reach"),
             EffectId("ii-1/r_wayfinding_level"))
"""Another row does these. The hunt's own odds take the 15 by the flag boar_many, which never holds where the sounder was scattered.
Davy leaves the post by the answer that gives him the spear, which sets davy_is=town. What the piece asks of whoever holds the working is
v-5/r_hold_roll with v-5/r_hold_piece.
A walker's pace by the Wayfinding level is the
skill's (skills/tops.speed), and every card the rate names goes by that skill.
The step farther that the ringed cache buys is the walk_far card, which opens once it is built."""
CARTED: Mapping[Target, str] = {Flow.RAIDS: "raid", Event("game:cart_trip", None): "cart"}
"""What the carts and the roads do."""

_BY_ITEM: Mapping[str, Mapping[On, Mapping[str, int]]] = {
    "E3": {On.CAP: {"snares": 1},
           On.NEED: {"days": 1, "people": 8, "percent": 2},
           # A cost that i-2/r_mary_wall takes already.
           On.YIELD: {"percent": 2}, On.HOURS: {"claim": 4, "visit": 9}},
    "E5": {On.CAP: {"people": 4, "places": 4, "tenths": 3}, On.NEED: {"counted": 3},
           On.STORE: {"counted": 10}, On.HOURS: {"to have": 1, "people": 6}},
    # A walker's own mark, the dog and one good lesson (EN108); whom a bright night lays up.
    "E6": {On.ODDS: {"percent": 2}},
    "E10": {On.CAP: {"season": 11, "week": 2}, On.NEED: {"loads": 49, "charwood_loads": 1, "fires season": 4},
            On.STORE: {"loads": 2, "fires season": 1},
            On.HOURS: {"season": 53}},
    "S1": {On.CAP: {"carts": 1, "loads": 2, "fraction_of_load": 1, "percent": 1, "legs_guarded": 1,
                    "teams": 1},
           On.NEED: {"fires each raid": 2, "fires each cart": 1},
           # Raids' visits: r_ounce_cans, r_ounce_cart, r_house_load.
           On.STORE: {"fires each cart": 1, "fires once load": 1, "fires visit": 3}},
    "S3": {On.CAP: {"lamps": 1, "elsewhere": 3, "lamp_can": 1}, On.ODDS: {"fraction": 2},
           On.NEED: {"lamp_nights": 2, "elsewhere": 12},
           On.STORE: {"elsewhere": 1}, On.HOURS: {"visit": 1}},
    "S4": {On.CAP: {"nights": 2, "half_nights": 5, "steps": 1, "runs": 1},
           On.STORE: {"packs": 1}, On.YIELD: {"loads": 2}},
    "S6": {On.CAP: {"hearth_stack": 1}, On.NEED: {"points": 1}, On.STORE: {"points": 3}, On.YIELD: {"points": 3, "times": 1}},
    # Ruling 1093: what `unread` finds, of the later acts.
    "1093": {On.TIME: {"state": 22, "person": 11, "crew": 3}, On.MARK: {"mark": 1}, On.LESSER_NEED: {"lesser_need": 13},
             On.SHARE: {"times": 3}},
}
"""The rates that a later item brings and that go by kind: by that item, then by what `kind` or `owing` calls them, and how many.
Those that go one by one are in plan.OWED_RATES. An item that brings some lowers their count or takes the entry off. No count is ever raised."""


def _summed() -> Counter[tuple[On, str]]:
    """How many of each are owed, by every item that owes some."""
    out = Counter[tuple[On, str]]()
    for ons in _BY_ITEM.values():
        out.update({(on, what): n for on, kinds in ons.items() for what, n in kinds.items()})
    return out


OWED: Mapping[tuple[On, str], int] = _summed()


def kind(effect: Effect) -> str | None:
    """What it is about a rate that the economy can't do yet. None when it can."""
    if effect.on is On.SPEED:  # One that teaches is read by skills/pupils.py.
        if Flow.TOWN in effect.reaches:
            return "town"
        names_card = any(isinstance(t, CardTarget) for t in (*effect.reaches, *effect.within))
        names_skill = any(isinstance(t, SkillTarget) for t in effect.reaches)
        return None if effect.meant is Meant.LEARNING else "card" if names_card else "skill" if names_skill else None
    if effect.on not in (*AMOUNTS, On.CAP):
        return unread(effect)
    if isinstance(effect.amount, Measured):
        return "game"
    if effect.held_in not in (None, Holder.CELLAR):
        return effect.held_in.value
    if effect.every != 1:
        return "every"
    if effect.after is not None and effect.after.rate is not None:
        return "after"
    if effect.unit not in (None, NIGHTS_OF_WOOD, NIGHTS_OF_MEALS) and not spoils(effect):
        return effect.unit
    if effect.held_in is Holder.CELLAR:
        return None
    # Whose it is, the town's or the place's, no field says yet.
    if not town_stores(effect) or effect.on is On.YIELD and effect.per is Per.DAY and at_place(effect):
        return "elsewhere"
    if effect.out_of is not None and effect.per is not Per.ONCE:
        return "from"
    if any(isinstance(t, Measured) and t not in (*COUNTS, HAULERS, SUNK_STONE) or isinstance(t, CrewTarget) and effect.on is On.CAP for t in effect.each):
        return "counted"
    if effect.op in (Do.TIMES, Do.DIVIDE) and effect.on in (On.STORE, On.YIELD) or effect.op is Do.SET and effect.on is On.STORE:
        return "level" if effect.on is On.STORE else "times"
    wrong = effect.per not in CAPS if effect.on is On.CAP else effect.per is Per.STANDING and effect.op is not Do.TIMES
    return effect.per.value if wrong else None


def unread(effect: Effect) -> str | None:
    """What it is about a time, a mark, a lesser need, a share or a split that nothing reads, where its fields say that much. A party
    reads a time that reaches cards or the crossing (cardlife/parties.py), and one on a person that says how it lays them up is
    read by cardlife/hurts.py. Nothing reads another on a state, a person or a crew."""
    if effect.on is On.TIME:
        kinds = (("state", StateTarget), ("person", PersonTarget), ("crew", CrewTarget))
        word = next((word for word, kind_of in kinds if all(isinstance(t, kind_of) for t in effect.reaches)), None)
        return None if word == "person" and effect.hurt else word
    if effect.on is On.MARK and (of_a_walk(effect) or of_a_night(effect)):
        return None
    if effect.on in (On.MARK, On.LESSER_NEED):
        return effect.on.value
    if effect.on is On.SHARE and effect.op is Do.TIMES:
        return "times"
    return "each" if effect.on is On.SPLIT and effect.per is Per.EACH else None


def owing(catalogue: Catalogue) -> Counter[tuple[On, str]]:
    """How many there are of each, but for those that plan.py names one by one."""
    passed_on, plan = handed(catalogue), plan_of(catalogue)
    billed = {name for line in catalogue.bill for name in line.price}
    done = {e.id for by in (plan.on_card, plan.on_pay, plan.awaiting) for rates in by.values() for e in rates} | {
        e.id for e in (*plan.daily, *plan.day_changes, *clerk_rates(catalogue), *plan.owed_once, *plan.owed_anew, *plan.draws, *plan.at_post, *plan.town_feeds, *plan.scaling, *plan.spoiling,
                       *plan.raiding, *(e for rates in plan.paced.values() for e in rates), *of_pools(catalogue), *of_runs(catalogue), *of_beds(catalogue), *of_other_hands(catalogue), *(e for e in catalogue.effects.values() if brought_home(e, catalogue) != e), *intakes(catalogue).values(), *(e for e in catalogue.effects.values() if e.id in billed and counted(e)), *crops(catalogue), *warmed(catalogue), *of_the_road(catalogue), *(e for e in map(catalogue.effects.get, (*BY_WORKS, CRACK, MEND, STONE, SILVER, HER_SHARE, POST_SAVED, R_JAR, COMB, IN_THE_POT, FIRST_GOODS, R_LIT_SHEETS, R_ONE_SHEET, R_LETTERS_DAY, R_DAWN_PRUDENCE, *TURNS, *SAID, *BY_PARTY, *ELSEWHERE)) if e), *(e for e in catalogue.effects.values() if is_gift(e) or e.instead_of or stage_hours(e) in catalogue.cards), *rates_of(catalogue).read, *(e for e in catalogue.effects.values() if shifts(e)), *turns.short(catalogue).values())} | {e.load.worth for e in catalogue.effects.values() if e.load}
    left = ((e.on, lacking(e, passed_on)) for e in (on_heap(e, catalogue.heaps) for e in catalogue.effects.values()) if e.id not in LATER and e.id not in done)
    return Counter((on, what) for on, what in left if what)


_BY_THE_TIME = (Per.SEASON, Per.WEEK, Per.VISIT)
_HEADS = frozenset({"people", "guards", "crews", "shifts"})


def of_a_day(effect: Effect) -> str:
    """What a rate on hours is, when it is no answer's cost: hours it takes of somebody's day, hours it gives them to have, or how many
    people there are for something."""
    if effect.per in _BY_THE_TIME:
        return effect.per.value
    return "people" if effect.unit in _HEADS else "claim" if is_less(effect) else "to have"


def lacking(effect: Effect, passed_on: Set[EffectId]) -> str | None:
    """What the economy can't do of a rate. A start is done as it falls due (economy/fires.py), and never as a pay. A pool's is only read. One that falls due
    as something happens, and is no card's pay and no answer's cost, needs somebody to say when. What is read of raids and of worth is in
    plan.raiding, and nothing else is."""
    if effect.on is On.ODDS:
        return None if built(effect) else effect.unit or "fraction"
    if seats(effect) or fewer_fed(effect):
        return None
    if effect.on in (On.RAIDS, On.WORTH):
        return effect.unit or effect.per.value
    if effect.on is On.HOURS:
        return None if effect.id in passed_on and cost_in_hours(effect) else of_a_day(effect)
    if effect.on is On.STORE and effect.op is Do.SET and any(isinstance(t, StoreTarget) and t.store in POOLS for t in effect.reaches):
        return None
    if effect.id not in passed_on and town_stores(effect) and starts(effect) or none_comes_back(effect):
        return None
    if what := kind(effect):
        return what
    if effect.on in AMOUNTS and effect.per not in (*RUNS, Per.STANDING) and effect.id not in passed_on and not fires(effect):
        return f"fires {effect.per.value} {cause(effect)}".rstrip()
    return None


def cause(effect: Effect) -> str:
    """What makes a rate fire that no card's finish does, or what it moves that is no store. Empty for a visit and a season."""
    if effect.per not in (Per.ONCE, Per.EACH, Per.USED):
        return ""
    if moves := set(town_stores(effect)) & NO_STORE:
        return CARTED.get(effect.each[0], "load") if effect.each else "hours" if HAND_HOURS in moves else "load"
    first = effect.each[0]
    if isinstance(first, Event):
        return CARTED.get(first, "event")
    return "raid" if isinstance(first, Flow) else "count" if isinstance(first, StateTarget) else "card"


def check(catalogue: Catalogue) -> None:
    """Raises for a rate that nothing does and no item owes."""
    if over := {what: n for what, n in owing(catalogue).items() if n > OWED.get(what, 0)}:
        names = sorted(f"{on.value} {what} ({n})" for (on, what), n in over.items())
        raise ValueError(f"nothing in the economy does these rates: {names}. Bring them, never raise a count in economy/owners.py")
