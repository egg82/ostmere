"""Who brings each rate on a store, a need, a yield or a cap that nothing in the economy does yet. Every other such rate has its
place in plan.py, or is a cost or a pay that changes.py takes."""
from collections import Counter
from collections.abc import Mapping

from ..design.catalogue import Catalogue
from ..design.effects import CrewTarget, Do, Effect, Event, Flow, Measured, On, Per, StateTarget, Target
from .plan import AMOUNTS, HAND_HOURS, HOURS, NO_STORE, fires, handed, town_stores

RUNS = {*HOURS, Per.NIGHT}
CARTED: Mapping[Target, str] = {Flow.RAIDS: "raid", Event("game:cart_trip", None): "cart"}
"""What the carts and the roads do."""

_BY_ITEM: Mapping[str, Mapping[On, Mapping[str, int]]] = {
    "E3": {On.CAP: {"cards": 2, "cards_retired": 1, "kinds_of_work": 1, "solo_cards": 1, "entries": 1, "snares": 1, "pieces": 1},
           On.NEED: {"fires once hours": 4, "hand_hours": 5, "people_days": 2, "days": 7, "people": 21, "percent": 4},
           On.YIELD: {"times": 29, "fraction": 10, "hand_hours": 2, "percent": 2, "standing": 1}},
    "E4": {On.CAP: {"day": 1, "each": 1, "once": 4, "sections": 1},
           On.NEED: {"fires each event": 1, "fires each count": 1, "fires used count": 1, "fraction": 9},
           On.STORE: {"fires each event": 5, "fires each count": 1, "fires used card": 1, "level": 9, "standing": 5, "game": 4, "fraction": 3,
                      "beds_of_barley": 1, "cartloads": 1, "casks": 1, "days": 1, "nights_of_wood": 2, "sowings": 1, "suppers": 1},
           On.YIELD: {"fires each event": 1, "elsewhere": 35, "game": 1, "beds_covered": 1, "meals": 1,
                      "roots": 2}},
    "E5": {On.CAP: {"people": 23, "places": 5, "beds": 1, "tenths": 3, "counted": 2}, On.NEED: {"counted": 10},
           On.STORE: {"counted": 14}},
    "E8": {On.STORE: {"fires visit": 5}},
    "E10": {On.CAP: {"season": 13, "week": 2, "meals": 1}, On.NEED: {"loads": 49, "charwood_loads": 1, "fires season": 11},
            On.STORE: {"loads": 3, "fires season": 8}, On.YIELD: {"fires season": 2}},
    "S1": {On.CAP: {"carts": 4, "loads": 5, "fraction_of_load": 3, "percent": 4, "fraction": 5, "sacks": 1, "legs_guarded": 1,
                    "flag": 1, "teams": 1},
           On.NEED: {"fires each raid": 6, "fires each cart": 1, "fires each load": 1, "fires once load": 1},
           On.STORE: {"fires each raid": 2, "fires each cart": 1, "fires once load": 1}, On.YIELD: {"fires each load": 1}},
    "S3": {On.CAP: {"measures": 2, "lamps": 2, "elsewhere": 8},
           On.NEED: {"measures": 66, "lamp_nights": 3, "nights_of_the_road": 1, "housings": 1, "elsewhere": 15},
           On.STORE: {"elsewhere": 23}, On.YIELD: {"measures": 4}},
    "S4": {On.CAP: {"nights": 7, "half_nights": 4, "steps": 3, "runs": 2, "caps_in_place_of_strips": 1, "loads_a_stay": 1},
           On.STORE: {"packs": 1}, On.YIELD: {"crates": 1, "loads": 10, "map_sheets": 2, "runs": 1, "packs_of_two_pelts": 1}},
    "S5": {On.YIELD: {"sheets": 1}},
    "S6": {On.CAP: {"hours": 1, "points": 1}, On.NEED: {"points": 1}, On.STORE: {"points": 3}, On.YIELD: {"points": 3}},
}
"""The ONE list of rates that a later item brings, by that item, then by what `kind` or `owing` calls them, and how many. An item
that brings some lowers their count or takes the entry off. No count is ever raised."""
OWED: Mapping[tuple[On, str], tuple[str, int]] = {
    (on, what): (item, n) for item, ons in _BY_ITEM.items() for on, kinds in ons.items() for what, n in kinds.items()}


def kind(effect: Effect) -> str | None:
    """What it is about a rate that the economy can't do yet. None when it can."""
    if effect.on not in (*AMOUNTS, On.CAP):
        return None
    if isinstance(effect.amount, Measured):
        return "game"
    if effect.unit is not None and not spoils(effect):
        return effect.unit
    if not town_stores(effect):
        return "elsewhere"
    if any(isinstance(t, CrewTarget | Measured) for t in effect.each):
        return "counted"
    if effect.op in (Do.TIMES, Do.DIVIDE) and effect.on in (On.STORE, On.YIELD) or effect.op is Do.SET and effect.on is On.STORE:
        return "level" if effect.on is On.STORE else "times"
    wrong = effect.per is not Per.STANDING if effect.on is On.CAP else effect.per is Per.STANDING and effect.op is not Do.TIMES
    return effect.per.value if wrong else None


def spoils(effect: Effect) -> bool:
    """A part of what is there, lost by the day or night."""
    return effect.unit == "fraction" and effect.per in (Per.DAY, Per.NIGHT) and effect.on in (On.STORE, On.NEED)


def owing(catalogue: Catalogue) -> Counter[tuple[On, str]]:
    """How many there are of each. One that falls due as something happens, and is no card's pay and no answer's cost, needs
    somebody to say when."""
    passed_on = handed(catalogue)
    out = Counter[tuple[On, str]]()
    for effect in catalogue.effects.values():
        if what := kind(effect):
            out[effect.on, what] += 1
        elif effect.on in AMOUNTS and effect.per not in (*RUNS, Per.STANDING) and effect.id not in passed_on and not fires(effect):
            out[effect.on, f"fires {effect.per.value} {cause(effect)}".rstrip()] += 1
    return out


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
    if over := {what: n for what, n in owing(catalogue).items() if n > OWED.get(what, ("", 0))[1]}:
        names = sorted(f"{on.value} {what} ({n})" for (on, what), n in over.items())
        raise ValueError(f"nothing in the economy does these rates: {names}. Bring them, never raise a count in economy/owners.py")
