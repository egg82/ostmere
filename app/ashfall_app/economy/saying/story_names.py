"""The `game:` names that count from what the story has set down: a day it keeps, a figure or a name on one of its sheets."""
from collections.abc import Callable, Mapping
from fractions import Fraction
from itertools import pairwise

from ...design.conditions import Atom, Fact
from ...design.cards import SetTo
from ...design.ids import BeatId, EffectId, StateId
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import listed
from ...engine.core.ids import AnswerId, CardId, OfferId
from ..cards import goes_now
from ..hands.pace import whole_scribes
from ..limits.kinds import IN_HOURS
from ..placing.scribes import clerks
from ..stores import mouths
from .asked import TownAsked, amount
from .share_days import nights_till


def _days_baldwin_came(town: TownAsked) -> Fraction:
    """Today is counted."""
    days = town.facts.value((Fact.DAYS, "walk_in"))
    if not isinstance(days, int):
        raise NoNumber("nobody has walked in")
    return Fraction(days + 1)


def _bowls_tonight(town: TownAsked) -> Fraction:
    """With the clerk's while she is at home, who is on nobody's roster."""
    return Fraction(mouths(town.at.town) + (town.facts.value((Fact.STATE, "clerk_is")) == "home"))


def _far_table_give(town: TownAsked) -> Fraction:
    """To the nearest ten."""
    answers = town.catalogue.questions[OfferId("o_far_table")].answers
    gift = next(a for a in answers if a.id == AnswerId("broken")).gives[0].amount
    return Fraction((gift + 5) // 10 * 10)


def _wards_paid(town: TownAsked) -> str:
    """The season's bill's lines that ui-words has a `laid_` word for, each paid for while its flag stands."""
    words = town.catalogue.called
    paid = [words[row] for line in sorted(town.catalogue.bill, key=lambda b: b.order)
            if (row := f"state:laid_{line.id}") in words and town.facts.holds(Atom(Fact.STATE, str(line.id)))]
    if not paid:
        raise NoNumber("no ward laid")
    return listed(paid)


def _scribes_free(town: TownAsked) -> Answer:
    """A clerk who can't write sits beside nobody."""
    return Fraction(max(0, len(whole_scribes(town.at.town)) - sum(n > 0 for n in clerks(town.at.town))))


def _beds_empty(town: TownAsked) -> Fraction:
    """Of the beds spare for walked-home clerks, by what the state beds_full counts. Past `beds_more` nothing says how many there are."""
    if town.facts.holds(Atom(Fact.STATE, "beds_more")):
        raise NoNumber("the beds aren't counted")
    taken = int(town.facts.holds(Atom(Fact.STATE, "clerk_is", against="home")))
    for count in ("clerks_in", "water_in", "deep_in"):
        number = town.facts.value((Fact.STATE, count))
        taken += number if isinstance(number, int) else 0
    return Fraction(max(0, SPARE_BEDS - taken))


def _city_walkers_gone(town: TownAsked) -> Fraction:
    went = town.facts.value((Fact.SENT, CardId("city_walk")))
    if not isinstance(went, frozenset) or not went:
        raise NoNumber("nobody has walked to the city")
    return Fraction(len(went))


def _days_since(town: TownAsked, scene: str) -> int:
    days = town.facts.value((Fact.DAYS, BeatId(scene)))
    if not isinstance(days, int):
        raise NoNumber(f"{scene} hasn't played")
    return days


def _days_order_changed(town: TownAsked) -> Fraction:
    """A later answer that raises who is told changes the order too, and no day is kept for that."""
    if town.facts.value((Fact.STATE, "o_entry")) != town.facts.value((Fact.STATE, "entry_is")):
        raise NoNumber("the order changed on a day that wasn't kept")
    return Fraction(_days_since(town, "entry_quiet"))


def _days_last_still(town: TownAsked) -> Fraction:
    """From the scene that turned it to the scene that turned the season after it."""
    season = StateId("season")
    turns = sorted(((ago, to.value) for beat in town.catalogue.beats.values()
                    if isinstance(to := beat.sets.get(season), SetTo) and isinstance(ago := town.facts.value((Fact.DAYS, beat.id)), int)),
                   key=lambda turn: -turn[0])
    for (began, to), (ended, _) in reversed(tuple(pairwise(turns))):
        if to == "still":
            return Fraction(began - ended)
    raise NoNumber("no Still has ended")


def _fingers_lost(town: TownAsked) -> Fraction:
    """`gone` is the whole hand, and no count."""
    hand = town.facts.value((Fact.STATE, "lawrence_hand"))
    if not isinstance(hand, str) or hand not in FINGERS:
        raise NoNumber("no count of fingers")
    return Fraction(FINGERS.index(hand))


def _card_days_kate(town: TownAsked) -> Fraction:
    """A name looked up, in days of the crew that looks (48 hand-hours, path IV-3)."""
    work = town.catalogue.cards[CardId("clerk_name")].work(town.facts.holds)
    if work is None:
        raise NoNumber("clerk_name has no work")
    return work / IN_HOURS["crew_days"]


def _nights_out(town: TownAsked) -> Fraction:
    """Till the stone is out, at the share that is set. He has five fingers on the hand."""
    stone = next((card for name in STONE if town.facts.holds((card := town.catalogue.cards[CardId(name)]).when)), None)
    if stone is None:
        raise NoNumber("no stone is being worked")
    return Fraction(min(5, nights_till(town, stone)))


def _since_birth(town: TownAsked) -> int:
    """As the states lying_in and light_work count it: from whichever of the two scenes was first."""
    return max((days for scene in ("birth_night", "night_far")
                if isinstance(days := town.facts.value((Fact.DAYS, BeatId(scene))), int)), default=0)


def _lying_in_days(town: TownAsked) -> Fraction:
    effects = town.catalogue.effects
    hard = town.facts.value((Fact.STATE, "birth_was")) == "hard"
    return amount(effects[EffectId("iv-5/r_lying_in")]) + (amount(effects[EffectId("iv-5/r_lying_in_hard")]) if hard else 0)


def _days_left(states: tuple[str, ...], length: Callable[[TownAsked], Fraction]) -> Callable[[TownAsked], Answer]:
    def left(town: TownAsked) -> Fraction:
        if not any(town.facts.holds(Atom(Fact.STATE, state)) for state in states):
            raise NoNumber(f"none of {states} holds")
        return length(town) - _since_birth(town)
    return left


def _party_water_burning(town: TownAsked) -> Fraction:
    trip = goes_now(town.at.town, town.catalogue.cards[CardId("water_burning")])
    if trip is None:
        raise NoNumber("nobody would go")
    return Fraction(len(trip.people))


STONE = "lift_long", "lift_short"
"""The same job in two lengths, of which one is open."""
SPARE_BEDS = 4
"""Spare for walked-home clerks at the act's start (path IV-1; the state beds_full is full at this many)."""
FINGERS = "whole", "one", "two", "three"
FROST_DAYS = 2
"""As far as the state frost_down counts (`days:…<2` in its rule)."""
STORY_NAMES: Mapping[str, Callable[[TownAsked], Answer]] = {
    "scribes_whole": lambda town: Fraction(len(whole_scribes(town.at.town))), "scribes_free": _scribes_free,
    "days_baldwin_came": _days_baldwin_came, "bowls_tonight": _bowls_tonight,
    "days_run_west": lambda town: amount(town.catalogue.effects[EffectId("iii-8/r_william_days")]),
    "far_table_give": _far_table_give,
    "wards_paid": _wards_paid,
    "beds_empty": _beds_empty, "card_days_kate": _card_days_kate, "city_walkers_gone": _city_walkers_gone,
    "days_denis_gate": lambda town: Fraction(_days_since(town, "watch_ask")), "days_last_still": _days_last_still,
    "nights_out_share": _nights_out, "days_order_changed": _days_order_changed, "fingers_lost": _fingers_lost,
    "days_lying_in_left": _days_left(("lying_in",), _lying_in_days),
    "days_light_work_left": _days_left(("lying_in", "light_work"), lambda town: amount(town.catalogue.effects[EffectId("iv-5/r_light_work")])),
    "party_water_burning": _party_water_burning, "frost_down": lambda town: Fraction(FROST_DAYS),
}
